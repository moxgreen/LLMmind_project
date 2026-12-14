# written with AI assistance: Claude Code, Claude Opus 5.5 (claude-opus-5-5)
# last AI edit: 2026-12-14, see docs/changelog/developers/ for details
import argparse

import numpy as np
import pandas as pd

from libraries.compute_alignment import compute_common_neighbours
from libraries.compute_nearest_neighbours import create_neighbour_mask
from libraries.compute_relabelled_alignment import (
    compute_relabelled_common_neighbours_for_all_k,
    compute_topk_on_concept_subset,
    encode_brain_nearest_neighbours,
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

def alignment_tests(embedding_path, brain_neighbours_df, similarity_type, args):
    # the pipeline's model-level test: model neighbours recomputed on the brain's concepts,
    # the model side relabelled with the pipeline's stream, every k from one set of shuffles
    concepts = brain_neighbours_df["concept"].unique()
    max_k = max(args.numbers_of_neighbours)
    brain_neighbours = encode_brain_nearest_neighbours(
        brain_neighbours_df,
        concepts,
        max_k,
    )
    model_neighbours = compute_topk_on_concept_subset(
        read_parquet(embedding_path),
        concepts,
        max_k,
        similarity_type,
    )
    null_by_k = compute_relabelled_common_neighbours_for_all_k(
        brain_neighbours,
        model_neighbours,
        args.numbers_of_neighbours,
        args.number_of_relabellings,
        args.random_seed,
    )
    results = []

    for k in args.numbers_of_neighbours:
        mask, concept_indices = create_neighbour_mask(brain_neighbours[:, :k])
        observed = compute_common_neighbours(
            model_neighbours[:, :k],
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

def published_significance(model, stimuli_type, similarity_type, k, args):
    # the published p-value of a trained model and its q-value among every model of the
    # dataset, similarity type and k, as in the main pipeline
    p_by_model = read_model_level_empirical_p_values(
        args.alignment_summary,
        DATASET,
        similarity_type,
        k,
    )
    labels = list(p_by_model)
    q_values = benjamini_hochberg(np.asarray([p_by_model[label] for label in labels]))
    label = model_key(model, stimuli_type)

    return p_by_model[label], q_values[labels.index(label)]

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--brain_neighbours",
                        nargs = "+",
                        required = True,
                        help = "One brain nearest-neighbour file per similarity type, in the order of --similarity_types")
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
    parser.add_argument("--alignment_summary",
                        required = True)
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

    # the embeddings of every model with its trained and its random weights
    runs = []

    models = list(zip(args.models, args.stimuli_types, args.trained_embeddings))

    for model_i, (model, stimuli_type, trained_path) in enumerate(models):
        runs.append((model, stimuli_type, "trained", pd.NA, trained_path))

        for seed_i, seed in enumerate(args.seeds):
            path = args.untrained_embeddings[model_i*len(args.seeds) + seed_i]
            runs.append((model, stimuli_type, "random", seed, path))

    # the test of every run under every similarity type
    rows = []

    for similarity_type, brain_path in zip(
        args.similarity_types,
        args.brain_neighbours,
    ):
        brain_neighbours_df = read_parquet(brain_path)

        for model, stimuli_type, weights, seed, path in runs:
            for result in alignment_tests(
                path,
                brain_neighbours_df,
                similarity_type,
                args,
            ):
                rows.append(
                    {
                        "similarity_type": similarity_type,
                        "model": model,
                        "stimuli_type": stimuli_type,
                        "weights": weights,
                        "seed": seed,
                        **result,
                    }
                )

    results = pd.DataFrame(rows)

    # the trained models must reproduce their published p-values; their q-value is the
    # published one, the random models' q-value is BH across the models of one seed
    trained = results["weights"] == "trained"

    for index, row in results[trained].iterrows():
        published_p, published_q = published_significance(
            row["model"],
            row["stimuli_type"],
            row["similarity_type"],
            row["number_of_neighbours"],
            args,
        )

        if abs(row["p"] - published_p) > PUBLISHED_TOLERANCE:
            raise ValueError(
                f"{row['model']} {row['similarity_type']} "
                f"k={row['number_of_neighbours']}: recomputed p-value {row['p']} "
                f"differs from the published {published_p}"
            )

        results.loc[index, "q"] = published_q

    family = ["similarity_type", "number_of_neighbours", "seed"]
    results.loc[~trained, "q"] = (
        results[~trained].groupby(family)["p"].transform(benjamini_hochberg)
    )

    # save the table, the trained and random rows of a model next to each other
    results = results.sort_values(
        ["similarity_type", "number_of_neighbours", "model", "weights"],
        ascending = [True, True, True, False],
        kind = "stable",
    )
    results.to_csv(args.model_level_untrained_models, sep = "\t", index = False)

if __name__ == "__main__":
    main()
