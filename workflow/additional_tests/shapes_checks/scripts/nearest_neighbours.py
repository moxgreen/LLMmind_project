# written with AI assistance: Claude Code, Claude Opus 5.5 (claude-opus-5-5)
# last AI edit: 2026-12-14, see docs/changelog/developers/ for details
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
)
from libraries.compute_similarity import normalize_fn_for_similarity_type
from libraries.compute_statistics import (
    benjamini_hochberg,
    empirical_upper_tail_p_value,
    model_level_significance,
)
from libraries.manage_model_metadata import model_key
from libraries.parquet_io import read_parquet
from libraries.relabelled_rsa import PUBLISHED_TOLERANCE, brain_matrix
from libraries.summarise_model_level import summarise_model_level

DATASET = "narratives"

def nearest_neighbour_tests(excluded, args):
    # the published model-level nearest-neighbour test without the excluded units: brain
    # and model neighbours recomputed among the kept units, the model side relabelled, BH
    # across the models
    units, isc = brain_matrix(args.brain_embeddings)
    kept = ~np.isin(units, excluded)
    k = args.number_of_neighbours
    results = []

    for similarity_type in args.similarity_types:
        brain_neighbours, _ = compute_blockwise_topk_from_embeddings(
            isc[kept],
            k,
            normalize_fn_for_similarity_type(similarity_type),
        )
        mask, concept_indices = create_neighbour_mask(brain_neighbours)

        for model, path in zip(args.models, args.model_embeddings):
            model_neighbours = compute_topk_on_concept_subset(
                read_parquet(path),
                units[kept],
                k,
                similarity_type,
            )
            observed = compute_common_neighbours(
                model_neighbours,
                mask,
                concept_indices,
            ).sum()
            null = compute_relabelled_common_neighbours_for_all_k(
                brain_neighbours,
                model_neighbours,
                [k],
                args.number_of_relabellings,
                args.random_seed,
            )[k].sum(axis = 1, dtype = np.int64)
            # enrichment as in the pipeline: observed over the mean relabelled alignment
            results.append(
                {
                    "similarity_type": similarity_type,
                    "model": model,
                    "units": int(kept.sum()),
                    "alignment": observed/(kept.sum()*k),
                    "null_mean_alignment": null.mean()/(kept.sum()*k),
                    "enrichment": observed/null.mean(),
                    "p": empirical_upper_tail_p_value(
                        (null >= observed).sum(),
                        len(null),
                    ),
                }
            )

    results = pd.DataFrame(results)
    results["q"] = results.groupby("similarity_type")["p"].transform(
        benjamini_hochberg
    )

    return results

def require_published_p_values(tests, args):
    # the test on all units must reproduce the pipeline's model-level p-values
    for similarity_type, group in tests.groupby("similarity_type"):
        published, _ = model_level_significance(
            [model_key(model, "language") for model in group["model"]],
            args.alignment_summary,
            DATASET,
            similarity_type,
            args.number_of_neighbours,
        )
        difference = np.abs(group["p"].to_numpy() - published).max()

        if difference > PUBLISHED_TOLERANCE:
            raise ValueError(
                f"{DATASET} {similarity_type}: recomputed nearest-neighbour p-values "
                f"differ from the published ones by up to {difference}"
            )

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--brain_embeddings",
                        required = True)
    parser.add_argument("--models",
                        nargs = "+",
                        required = True)
    parser.add_argument("--model_embeddings",
                        nargs = "+",
                        required = True)
    parser.add_argument("--alignment_summary",
                        required = True)
    parser.add_argument("--number_of_neighbours",
                        type = int,
                        required = True)
    parser.add_argument("--shapes_tasks",
                        nargs = "+",
                        required = True)
    parser.add_argument("--similarity_types",
                        nargs = "+",
                        required = True)
    parser.add_argument("--number_of_relabellings",
                        type = int,
                        required = True)
    parser.add_argument("--random_seed",
                        type = int,
                        required = True)
    parser.add_argument("--model_level_nearest_neighbours",
                        required = True)
    parser.add_argument("--summary_nearest_neighbours",
                        required = True)
    args = parser.parse_args()

    # the test on all tasks, checked against the published p-values, and without Shapes
    tables = []

    for label, excluded in {"none": [], "shapes": args.shapes_tasks}.items():
        tests = nearest_neighbour_tests(excluded, args)

        if not excluded:
            require_published_p_values(tests, args)

        tables.append(tests.assign(check = f"without {label}"))

    # save the model-level results and their summary over the models
    model_level = pd.concat(tables, ignore_index = True)[
        [
            "check",
            "similarity_type",
            "model",
            "units",
            "alignment",
            "null_mean_alignment",
            "enrichment",
            "p",
            "q",
        ]
    ]
    summary = summarise_model_level(
        model_level,
        ["check", "similarity_type", "units"],
        ["alignment", "null_mean_alignment", "enrichment"],
    )

    for path, table in {
        args.model_level_nearest_neighbours: model_level,
        args.summary_nearest_neighbours: summary,
    }.items():
        table.to_csv(path, sep = "\t", index = False, float_format = "%.6g")

if __name__ == "__main__":
    main()
