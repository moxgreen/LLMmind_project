# written with AI assistance: Claude Code, Claude Fable 5.2 (claude-fable-5-2)
# last AI edit: 2026-12-14, see docs/changelog/developers/ for details
import argparse
from itertools import combinations_with_replacement

import numpy as np
import pandas as pd

from libraries.compute_alignment import read_relabelled_alignment_scores
from libraries.compute_relabelled_alignment import total_common_neighbours_and_null
from libraries.compute_statistics import (
    benjamini_hochberg, 
    empirical_upper_tail_p_value, 
)
from libraries.parquet_io import read_parquet
from libraries.relabelled_rsa import (
    PUBLISHED_TOLERANCE, 
    brain_matrix, 
    draw_permutations, 
    pair_ranks, 
    read_published_spearman, 
    require_published_coefficient, 
    similarity_matrices, 
    to_square, 
)
from libraries.summarise_model_level import summarise_model_level

# the level below which a test counts as significant, as in the summary tables
SIGNIFICANCE_LEVEL = 0.05

# two RSA coefficients closer than this are equal up to rounding: far above the rounding
# error, far below the smallest difference between two coefficients of the story datasets
RSA_TIE_TOLERANCE = 1e-9

NEAREST_NEIGHBOURS = "nearest_neighbours"
RSA = "rsa"

# a family is one Benjamini-Hochberg family of the pipeline: these columns name it
FAMILY_KEYS = ["relative_depth", "dataset", "check", "measure", "number_of_neighbours"]

def upper_tail_p_values(observed, null, tolerance):
    # the pipeline's upper-tail p-value of each observed score from its null scores (the
    # rows of null), a null score within the tolerance of the observed one counting as
    # at least as large
    return empirical_upper_tail_p_value(
        (null >= observed - tolerance).sum(axis = 0), 
        len(null), 
    )

def published_p_values(family, published, label):
    # the published p-values, checked against the null. A null coefficient equal to the
    # observed one up to rounding falls on either side of it in the pipeline, so a published
    # p-value must lie between the p-values without and with such ties; sums of common
    # neighbours are integers, their tolerance is 0 and the two are the same
    bounds = [
        upper_tail_p_values(family["observed"], family["null"], tolerance)
        for tolerance in [-family["tie_tolerance"], family["tie_tolerance"]]
    ]
    outside = (
        (published < bounds[0] - PUBLISHED_TOLERANCE)
        | (published > bounds[1] + PUBLISHED_TOLERANCE)
    )

    if outside.any():
        raise ValueError(
            f"{label}: {outside.sum()} published p-values are not those of the "
            "recomputed null"
        )

    return published

def read_published_alignment(args):
    # one row per (k, model) of the dataset and similarity type in the alignment summary
    table = pd.read_csv(args.alignment_summary, sep = "\t")
    table = table[
        (table["dataset"] == args.dataset)
        & (table["similarity_type"] == args.similarity_type)
    ]

    return table.pivot(
        index = ["number_of_neighbours", "model"], 
        columns = "statistic", 
        values = "value", 
    )

def nearest_neighbour_family(number_of_neighbours, units, isc, kept, args):
    # the common neighbours of every model summed over the units, and their nulls: read from
    # the pipeline's outputs on all units, recomputed among the kept units otherwise
    if kept.all():
        published = read_published_alignment(args).loc[number_of_neighbours].loc[
            args.models
        ]
        observed = np.rint(
            published["observed_average_number_of_common_neighbours"]
            *published["number_of_concepts"]
        ).to_numpy(dtype = np.int64)
        null = np.column_stack(
            [
                read_relabelled_alignment_scores(path, number_of_neighbours).groupby(
                    "shuffle_id", 
                    sort = True, 
                    observed = True, 
                )["common_neighbours"].sum().to_numpy(dtype = np.int64)
                for path in args.relabelled_common_neighbours
            ]
        )
    else:
        totals = [
            total_common_neighbours_and_null(
                isc[kept], 
                read_parquet(path), 
                units[kept], 
                number_of_neighbours, 
                args.similarity_type, 
                args.number_of_relabellings, 
                args.random_seed, 
            )
            for path in args.model_embeddings
        ]
        observed = np.array([total for total, _ in totals], dtype = np.int64)
        null = np.column_stack([null for _, null in totals])

    family = {
        "measure": NEAREST_NEIGHBOURS, 
        "number_of_neighbours": number_of_neighbours, 
        "observed": observed, 
        "null": null, 
        # the sums become mean alignment scores
        "divisor": kept.sum()*number_of_neighbours, 
        "tie_tolerance": 0, 
    }

    if kept.all():
        family["p"] = published_p_values(
            family, 
            published["model_level_empirical_p_value"].to_numpy(), 
            f"{args.dataset} {number_of_neighbours}NN", 
        )

    return family

def relabelled_rsa_coefficients(brain, model_ranks, permutations, rows, columns):
    # the RSA coefficient of every model in every relabelling of its units (relabellings x
    # models). Relabelling the brain with the inverse of a permutation gives the coefficient
    # of the model relabelled with that permutation, so each relabelling is done once for
    # all models; the matrices are symmetric with an empty diagonal, so the sum over the
    # whole matrix counts every pair twice
    size = permutations.shape[1]
    brain_square = to_square(brain, size, rows, columns)
    model_squares = np.column_stack(
        [to_square(ranks, size, rows, columns).ravel() for ranks in model_ranks]
    )
    null = np.empty((len(permutations), len(model_ranks)))

    for shuffle_i, inverse in enumerate(np.argsort(permutations, axis = 1)):
        null[shuffle_i] = brain_square[inverse][:, inverse].ravel() @ model_squares/2

    return null

def rsa_family(kept, args):
    # the RSA coefficient of every model on the kept units, and its null
    similarity_type = args.similarity_type
    _, matrices = similarity_matrices(
        args.brain_embeddings, 
        args.models, 
        args.model_embeddings, 
        [similarity_type], 
    )
    positions = np.flatnonzero(kept)
    rows, columns = np.triu_indices(len(positions), k = 1)
    brain = pair_ranks(matrices[similarity_type, "brain"], positions)
    model_ranks = [
        pair_ranks(matrices[similarity_type, model], positions)
        for model in args.models
    ]
    permutations = draw_permutations(
        len(positions), 
        args.number_of_relabellings, 
        args.random_seed, 
    )

    family = {
        "measure": RSA, 
        "number_of_neighbours": None, 
        "observed": np.array([brain @ ranks for ranks in model_ranks]), 
        "null": relabelled_rsa_coefficients(
            brain, 
            model_ranks, 
            permutations, 
            rows, 
            columns, 
        ), 
        "divisor": 1, 
        "tie_tolerance": RSA_TIE_TOLERANCE, 
    }

    if kept.all():
        published = read_published_spearman(args.spearman_summary)
        published = published[
            (published["dataset"] == args.dataset)
            & (published["similarity_type"] == similarity_type)
        ].set_index("model").loc[args.models]

        for model, coefficient in zip(args.models, family["observed"]):
            require_published_coefficient(
                coefficient, 
                published.loc[model, "observed_spearman_coefficient"], 
                f"{args.dataset} {similarity_type} {model}", 
            )

        family["p"] = published_p_values(
            family, 
            published["empirical_upper_tail_p_value"].to_numpy(), 
            f"{args.dataset} RSA", 
        )

    return family

def model_level_table(family, args):
    # one row per model, sorted by p-value: score, null mean and SD, enrichment (nearest
    # neighbours only), p (the published one on all units) and q (Benjamini-Hochberg
    # across the models)
    null_mean = family["null"].mean(axis = 0)
    enrichment = np.nan

    if family["measure"] == NEAREST_NEIGHBOURS:
        enrichment = family["observed"]/null_mean

    if "p" not in family:
        family["p"] = upper_tail_p_values(
            family["observed"], 
            family["null"], 
            family["tie_tolerance"], 
        )

    return pd.DataFrame(
        {
            "stimuli_type": args.stimuli_types, 
            "model": args.models, 
            "score": family["observed"]/family["divisor"], 
            "null_mean_score": null_mean/family["divisor"], 
            "null_sd_score": (
                family["null"].std(axis = 0, ddof = 1)/family["divisor"]
            ), 
            "enrichment": enrichment, 
            "p": family["p"], 
            "q": benjamini_hochberg(family["p"]), 
        }
    ).sort_values("p", kind = "stable")

def one_test(statistic, family):
    # one test per family: a statistic (median or mean) of the models' scores against the
    # same statistic in every relabelling, which all models share
    observed = statistic(family["observed"], axis = 0)
    null = statistic(family["null"], axis = 1)
    name = f"{statistic.__name__}_score"

    return {
        name: observed/family["divisor"], 
        f"{name}_null_mean": null.mean()/family["divisor"], 
        f"{name}_null_sd": null.std(ddof = 1)/family["divisor"], 
        f"{name}_p": upper_tail_p_values(observed, null, family["tie_tolerance"]), 
    }

def null_significant_tests(family):
    # the scores of every relabelling taken as observed: each model's p-value is the share of
    # its own null scores at least as large, and the tests below the level are counted before
    # (p) and after (q) Benjamini-Hochberg; one count per relabelling
    null = family["null"]
    p_values = np.column_stack(
        [
            len(null) - np.searchsorted(
                np.sort(scores), 
                scores - family["tie_tolerance"], 
                side = "left", 
            )
            for scores in null.T
        ]
    )/len(null)
    q_values = np.apply_along_axis(benjamini_hochberg, 1, p_values)

    return {
        "tests_p05": (p_values < SIGNIFICANCE_LEVEL).sum(axis = 1), 
        "tests_q05": (q_values < SIGNIFICANCE_LEVEL).sum(axis = 1), 
    }

def summary_row(family, model_level):
    # one row per family: the summary of its tests over the models, the Simes p-value, the
    # two single tests and the null of the numbers of significant tests
    row = summarise_model_level(
        model_level.assign(measure = family["measure"]), 
        ["measure"], 
        ["score", "enrichment", "p"], 
    ).drop(columns = "measure").iloc[0].to_dict()
    minimum_p = empirical_upper_tail_p_value(0, len(family["null"]))
    row["tests_at_minimum_p"] = np.isclose(model_level["p"], minimum_p).sum()
    # the Simes p-value, the minimum over i of M p_(i)/i, is the smallest q-value
    row["simes_p"] = model_level["q"].min()

    for statistic in [np.median, np.mean]:
        row.update(one_test(statistic, family))

    for name, counts in null_significant_tests(family).items():
        row[f"{name}_null_none"] = (counts == 0).mean()
        row[f"{name}_null_any"] = (counts > 0).mean()
        row[f"{name}_null_at_least_observed"] = (counts >= row[name]).mean()
        row[f"{name}_null_all"] = (counts == row["tests"]).mean()

    return row

def null_correlations(family, args):
    # Pearson correlation between the null scores of two models over the relabellings: its
    # median and range over the pairs of models, by the pair's stimulus types
    correlations = np.corrcoef(family["null"], rowvar = False)
    stimuli_types = np.asarray(args.stimuli_types)
    rows, columns = np.triu_indices(len(stimuli_types), k = 1)
    results = []

    for first, second in combinations_with_replacement(
        dict.fromkeys(args.stimuli_types), 
        2, 
    ):
        selected = (
            ((stimuli_types[rows] == first) & (stimuli_types[columns] == second))
            | ((stimuli_types[rows] == second) & (stimuli_types[columns] == first))
        )
        values = correlations[rows[selected], columns[selected]]
        results.append(
            {
                "stimuli_types": f"{first}-{second}", 
                "pairs": len(values), 
                "median_correlation": np.median(values), 
                "minimum_correlation": values.min(), 
                "maximum_correlation": values.max(), 
            }
        )

    return pd.DataFrame(results)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", 
                        required = True)
    parser.add_argument("--relative_depth", 
                        type = float, 
                        required = True)
    parser.add_argument("--brain_embeddings", 
                        required = True)
    parser.add_argument("--models", 
                        nargs = "+", 
                        required = True)
    parser.add_argument("--stimuli_types", 
                        nargs = "+", 
                        required = True)
    parser.add_argument("--model_embeddings", 
                        nargs = "+", 
                        required = True)
    parser.add_argument("--relabelled_common_neighbours", 
                        nargs = "+", 
                        required = True)
    parser.add_argument("--alignment_summary", 
                        required = True)
    parser.add_argument("--spearman_summary", 
                        required = True)
    parser.add_argument("--numbers_of_neighbours", 
                        type = int, 
                        nargs = "+", 
                        required = True)
    parser.add_argument("--excluded_block", 
                        help = "<name>=<unit>,<unit>: also test the dataset without these units")
    parser.add_argument("--similarity_type", 
                        required = True)
    parser.add_argument("--number_of_relabellings", 
                        type = int, 
                        required = True)
    parser.add_argument("--random_seed", 
                        type = int, 
                        required = True)
    parser.add_argument("--model_level", 
                        required = True)
    parser.add_argument("--summary", 
                        required = True)
    parser.add_argument("--null_correlations", 
                        required = True)
    args = parser.parse_args()

    # the checks: all units and, if a block is given, the dataset without it
    units, isc = brain_matrix(args.brain_embeddings)
    checks = {"none": []}

    if args.excluded_block:
        name, excluded = args.excluded_block.split("=")
        checks[name] = excluded.split(",")

    # the tables of every family of every check
    tables = {args.model_level: [], args.summary: [], args.null_correlations: []}

    for name, excluded in checks.items():
        kept = ~np.isin(units, excluded)
        families = [
            nearest_neighbour_family(number_of_neighbours, units, isc, kept, args)
            for number_of_neighbours in args.numbers_of_neighbours
        ] + [rsa_family(kept, args)]

        for family in families:
            keys = {
                "relative_depth": args.relative_depth, 
                "dataset": args.dataset, 
                "check": f"without {name}", 
                "measure": family["measure"], 
                "number_of_neighbours": family["number_of_neighbours"], 
            }
            model_level = model_level_table(family, args)
            summary = pd.DataFrame([summary_row(family, model_level)])

            for path, table in {
                args.model_level: model_level, 
                args.summary: summary, 
                args.null_correlations: null_correlations(family, args), 
            }.items():
                tables[path].append(table.assign(**keys))

    # save the tables, the family columns first
    for path, parts in tables.items():
        table = pd.concat(parts, ignore_index = True)
        table[
            FAMILY_KEYS + [column for column in table if column not in FAMILY_KEYS]
        ].to_csv(path, sep = "\t", index = False, float_format = "%.6g")

if __name__ == "__main__":
    main()
