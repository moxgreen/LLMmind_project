# written with AI assistance: Claude Code, Claude Opus 5.5 (claude-opus-5-5)
# last AI edit: 2026-12-17, see docs/changelog/developers/ for details
import argparse

import numpy as np
import pandas as pd

from libraries.compute_alignment import compute_common_neighbours
from libraries.compute_nearest_neighbours import (
    compute_blockwise_topk_from_embeddings,
    create_neighbour_mask,
)
from libraries.compute_relabelled_alignment import (
    compute_relabelled_common_neighbours_for_all_k,
    compute_topk_on_concept_subset,
    encode_brain_nearest_neighbours,
)
from libraries.compute_similarity import (
    extract_embedding_matrix,
    normalize_fn_for_similarity_type,
)
from libraries.compute_statistics import (
    benjamini_hochberg,
    empirical_upper_tail_p_value,
    read_model_level_empirical_p_values,
)
from libraries.manage_model_metadata import model_key
from libraries.parquet_io import read_parquet
from libraries.relabelled_rsa import PUBLISHED_TOLERANCE

DATASET = "caption_scene"
WHOLE_CORTEX = "whole_cortex"

def scalar_neighbours(values, number_of_neighbours, random_seed):
    # the concepts closest in value, ties broken at random: a single number has no
    # cosine, Pearson or Spearman similarity, and short features tie often
    distances = np.abs(values[:, None] - values[None, :])
    np.fill_diagonal(distances, np.inf)
    tie_break = np.random.default_rng(random_seed).random(distances.shape)

    return np.lexsort((tie_break, distances))[:, :number_of_neighbours]

def model_neighbours(path, weights, concepts, similarity_type, args):
    # model embeddings as in the pipeline; stimulus controls without the cap, which is
    # defined for model embeddings only
    max_k = max(args.numbers_of_neighbours)
    embedding_df = read_parquet(path)

    if weights != "control":
        return compute_topk_on_concept_subset(
            embedding_df,
            concepts,
            max_k,
            similarity_type,
        )

    positions = embedding_df.index.get_indexer(concepts)

    if (positions < 0).any():
        raise ValueError(
            f"{path} lacks {(positions < 0).sum()} of the brain's concepts"
        )

    feature_matrix = extract_embedding_matrix(embedding_df)[positions]

    if feature_matrix.shape[1] == 1:
        return scalar_neighbours(feature_matrix[:, 0], max_k, args.random_seed)

    neighbour_indices, _ = compute_blockwise_topk_from_embeddings(
        embedding_matrix = feature_matrix,
        number_of_neighbours = max_k,
        normalize_fn = normalize_fn_for_similarity_type(similarity_type),
    )

    return neighbour_indices

def alignment_tests(neighbours, brain_neighbours_df, args):
    # the pipeline's model-level test: the model side relabelled with the pipeline's
    # stream, every k from one set of shuffles
    concepts = brain_neighbours_df["concept"].unique()
    brain_neighbours = encode_brain_nearest_neighbours(
        brain_neighbours_df,
        concepts,
        max(args.numbers_of_neighbours),
    )
    null_by_k = compute_relabelled_common_neighbours_for_all_k(
        brain_neighbours,
        neighbours,
        args.numbers_of_neighbours,
        args.number_of_relabellings,
        args.random_seed,
    )
    results = []

    for k in args.numbers_of_neighbours:
        mask, concept_indices = create_neighbour_mask(brain_neighbours[:, :k])
        observed = compute_common_neighbours(
            neighbours[:, :k],
            mask,
            concept_indices,
        ).sum()
        null = null_by_k[k].sum(axis = 1, dtype = np.int64)
        results.append(
            {
                "number_of_neighbours": k,
                "alignment": observed/(len(concepts)*k),
                "null_mean_alignment": null.mean()/(len(concepts)*k),
                "enrichment": observed/null.mean(),
                "p": empirical_upper_tail_p_value((null >= observed).sum(), len(null)),
            }
        )

    return results

def published_significance(row, summary_path):
    # the published p-value of a trained model and its q-value among every model of the
    # dataset, similarity type and k, as in the main pipeline
    p_by_model = read_model_level_empirical_p_values(
        summary_path,
        DATASET,
        row["similarity_type"],
        row["number_of_neighbours"],
    )
    labels = list(p_by_model)
    q_values = benjamini_hochberg(np.asarray([p_by_model[label] for label in labels]))
    label = model_key(row["model"], row["stimuli_type"])

    return p_by_model[label], q_values[labels.index(label)]

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--regions",
                        nargs = "+",
                        required = True,
                        help = "whole_cortex, then the regions named by stimulus type")
    parser.add_argument("--brain_neighbours",
                        nargs = "+",
                        required = True,
                        help = "One brain nearest-neighbour file per region and similarity type, similarity types within each region")
    parser.add_argument("--alignment_summaries",
                        nargs = "+",
                        required = True,
                        help = "The published model-level statistics of each region, in the order of --regions")
    parser.add_argument("--similarity_types",
                        nargs = "+",
                        required = True)
    parser.add_argument("--models",
                        nargs = "+",
                        required = True)
    parser.add_argument("--stimuli_types",
                        nargs = "+",
                        required = True,
                        help = "The stimulus type of each model, in the order of --models")
    parser.add_argument("--seeds",
                        type = int,
                        nargs = "+",
                        required = True)
    parser.add_argument("--trained_embeddings",
                        nargs = "+",
                        required = True,
                        help = "One file per model, in the order of --models")
    parser.add_argument("--untrained_embeddings",
                        nargs = "+",
                        required = True,
                        help = "One file per model and seed, models in the order of --models, seeds within each model")
    parser.add_argument("--controls",
                        nargs = "+",
                        required = True)
    parser.add_argument("--control_stimuli_types",
                        nargs = "+",
                        required = True,
                        help = "The stimulus type of each control, in the order of --controls")
    parser.add_argument("--control_features",
                        nargs = "+",
                        required = True,
                        help = "One file per control, in the order of --controls")
    parser.add_argument("--numbers_of_neighbours",
                        type = int,
                        nargs = "+",
                        required = True)
    parser.add_argument("--number_of_relabellings",
                        type = int,
                        required = True)
    parser.add_argument("--random_seed",
                        type = int,
                        required = True)
    parser.add_argument("--model_level_untrained_models",
                        required = True)
    args = parser.parse_args()

    # the embeddings of every model with its trained and its random weights, then the
    # stimulus controls
    runs = []

    models = list(zip(args.models, args.stimuli_types, args.trained_embeddings))

    for model_i, (model, stimuli_type, trained_path) in enumerate(models):
        runs.append((model, stimuli_type, "trained", pd.NA, trained_path))

        for seed_i, seed in enumerate(args.seeds):
            path = args.untrained_embeddings[model_i*len(args.seeds) + seed_i]
            runs.append((model, stimuli_type, "random", seed, path))

    for control, stimuli_type, path in zip(
        args.controls,
        args.control_stimuli_types,
        args.control_features,
    ):
        runs.append((control, stimuli_type, "control", pd.NA, path))

    # the test of every run in every region under every similarity type
    rows = []

    brain_paths = iter(args.brain_neighbours)

    for region in args.regions:
        for similarity_type in args.similarity_types:
            brain_neighbours_df = read_parquet(next(brain_paths))
            concepts = brain_neighbours_df["concept"].unique()

            for model, stimuli_type, weights, seed, path in runs:
                neighbours = model_neighbours(
                    path,
                    weights,
                    concepts,
                    similarity_type,
                    args,
                )

                for result in alignment_tests(neighbours, brain_neighbours_df, args):
                    rows.append(
                        {
                            "region": region,
                            "similarity_type": similarity_type,
                            "model": model,
                            "stimuli_type": stimuli_type,
                            "weights": weights,
                            "seed": seed,
                            **result,
                        }
                    )

    results = pd.DataFrame(rows)

    # the trained models must reproduce their published p-values in the whole cortex and
    # in the region of their own stimulus type; in the whole cortex their q-value is the
    # published one
    summaries = dict(zip(args.regions, args.alignment_summaries))
    trained = results["weights"] == "trained"
    published = trained & (
        (results["region"] == WHOLE_CORTEX)
        | (results["region"] == results["stimuli_type"])
    )

    for index, row in results[published].iterrows():
        published_p, published_q = published_significance(row, summaries[row["region"]])

        if abs(row["p"] - published_p) > PUBLISHED_TOLERANCE:
            raise ValueError(
                f"{row['model']} {row['region']} {row['similarity_type']} "
                f"k={row['number_of_neighbours']}: recomputed p-value {row['p']} "
                f"differs from the published {published_p}"
            )

        if row["region"] == WHOLE_CORTEX:
            results.loc[index, "q"] = published_q

    # every other q-value is BH across the runs of one kind (trained, one seed of random,
    # control) in one region, similarity type and k
    family = ["region", "similarity_type", "number_of_neighbours", "weights", "seed"]
    others = ~(trained & (results["region"] == WHOLE_CORTEX))
    results.loc[others, "q"] = (
        results[others]
        .groupby(family, dropna = False)["p"]
        .transform(benjamini_hochberg)
    )

    # save the table, the runs of one region, similarity type and k in the order above
    results = results.sort_values(
        ["region", "similarity_type", "number_of_neighbours"],
        kind = "stable",
    )
    results.to_csv(args.model_level_untrained_models, sep = "\t", index = False)

if __name__ == "__main__":
    main()
