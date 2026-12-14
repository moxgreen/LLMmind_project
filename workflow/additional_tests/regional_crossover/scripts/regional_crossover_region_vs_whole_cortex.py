# written with AI assistance: Claude Code, Claude Opus 5.5 (claude-opus-5-5)
# last AI edit: 2026-12-14, see docs/changelog/developers/ for details

# generalised from the collaborator's test_narratives.py: the models of a dataset's stimulus
# type in its brain region and in the whole cortex, and a concept bootstrap of their difference
import argparse

import numpy as np
import pandas as pd

from libraries.compute_alignment import compute_alignment_scores
from libraries.compute_nearest_neighbours import read_nearest_neighbours

def load_neighbours(path, number_of_neighbours):
    # the stored neighbours, cut to number_of_neighbours, without duplicates and
    # self-neighbours
    df = read_nearest_neighbours(path, number_of_neighbours)
    df = df.drop_duplicates(subset = ["concept", "neighbour"])

    return df[df["concept"] != df["neighbour"]]

def restrict(df, concepts):
    return df[df["concept"].isin(concepts) & df["neighbour"].isin(concepts)]

def enrichment_matrix(model_neighbours, brain, number_of_neighbours):
    # models x concepts: shared neighbours over the chance expectation k_model k_brain/(N - 1),
    # on the concepts of the first model file that the brain file also has
    models = [load_neighbours(path, number_of_neighbours) for path in model_neighbours]
    concepts = np.intersect1d(models[0]["concept"].unique(), brain["concept"].unique())
    n = len(concepts)
    brain = restrict(brain, concepts)
    k_brain = brain.groupby("concept", observed = True).size().median()
    rows = []

    for model in models:
        model = restrict(model, concepts)
        k_model = model.groupby("concept", observed = True).size().median()
        common = compute_alignment_scores(model, brain, k_model)["common_neighbours"]
        rows.append(common.to_numpy()/(k_model*k_brain/(n - 1)))

    return np.vstack(rows), concepts

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--region",
                        required = True)
    parser.add_argument("--whole_cortex",
                        required = True)
    parser.add_argument("--model_neighbours",
                        nargs = "+",
                        required = True)
    parser.add_argument("--number_of_neighbours",
                        type = int,
                        required = True)
    parser.add_argument("--iterations",
                        type = int,
                        required = True)
    parser.add_argument("--seed",
                        type = int,
                        required = True)
    parser.add_argument("--percentiles",
                        nargs = 2,
                        type = float,
                        required = True)
    parser.add_argument("--regions",
                        required = True)
    args = parser.parse_args()

    # enrichment in each brain set, on the same concepts
    region, concepts = enrichment_matrix(
        args.model_neighbours,
        load_neighbours(args.region, args.number_of_neighbours),
        args.number_of_neighbours,
    )
    whole, whole_concepts = enrichment_matrix(
        args.model_neighbours,
        load_neighbours(args.whole_cortex, args.number_of_neighbours),
        args.number_of_neighbours,
    )

    if not np.array_equal(concepts, whole_concepts):
        raise ValueError("The region and the whole cortex have different concepts")

    # median over models of the mean over concepts
    region_value = np.median(region.mean(axis = 1))
    whole_value = np.median(whole.mean(axis = 1))

    # concept bootstrap of the difference
    rng = np.random.default_rng(args.seed)
    n = len(concepts)
    differences = np.empty(args.iterations)

    for iteration in range(args.iterations):
        resample = rng.integers(0, n, n)
        differences[iteration] = (
            np.median(region[:, resample].mean(axis = 1))
            - np.median(whole[:, resample].mean(axis = 1))
        )

    low, high = np.percentile(differences, args.percentiles)
    pd.DataFrame(
        [
            {"quantity": "region", "value": region_value},
            {"quantity": "whole cortex", "value": whole_value},
            {
                "quantity": "region - whole cortex",
                "value": region_value - whole_value,
                "ci_low": low,
                "ci_high": high,
                "excludes_zero": bool(low*high > 0),
            },
        ]
    ).assign(concepts = n, models = len(region)).to_csv(
        args.regions,
        sep = "\t",
        index = False,
        float_format = "%.6g",
    )

if __name__ == "__main__":
    main()
