# written with AI assistance: Claude Code, Claude Opus 5.5 (claude-opus-5-5)
# last AI edit: 2026-12-10, see docs/changelog/developers/ for details
import argparse

import pandas as pd

from libraries.compute_statistics import benjamini_hochberg
from libraries.summarise_model_level import summarise_model_level

# per summary table: the Benjamini-Hochberg family (as in the plots), the columns that split
# a family into summary rows, the model-level p-value and the statistics summarised
TABLES = {
    "model_brain": {
        "family": ["dataset", "similarity_type", "number_of_neighbours"],
        "groups": ["stimuli_type"],
        "p_value": "model_level_empirical_p_value",
        "statistics": [
            "observed_average_alignment_score",
            "empirical_null_mean_alignment_score",
        ],
    },
    "spearman": {
        "family": ["dataset", "similarity_type"],
        "groups": ["stimuli_type"],
        "p_value": "empirical_upper_tail_p_value",
        "statistics": [
            "observed_spearman_coefficient",
            "empirical_null_mean_spearman_coefficient",
        ],
    },
    "model_model": {
        "family": ["dataset", "similarity_type", "number_of_neighbours"],
        "groups": ["stimuli_types"],
        "p_value": "model_level_empirical_p_value",
        "statistics": [
            "observed_average_alignment_score",
            "empirical_null_mean_alignment_score",
        ],
    },
}

def model_level_table(path, table):
    # one row per model (or model pair), with one column per statistic
    scores = pd.read_csv(path, sep = "\t")
    index = [column for column in scores.columns if column not in ["statistic", "value"]]
    model_level = scores.pivot(
        index = index,
        columns = "statistic",
        values = "value",
    ).reset_index()

    # the stimulus types of a model pair in a fixed order, since a pair is stored once in
    # either order
    if table == "model_model":
        model_level["stimuli_types"] = [
            "-".join(sorted(pair))
            for pair in zip(model_level["stimuli_type_1"], model_level["stimuli_type_2"])
        ]

    return model_level

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--table",
                        choices = list(TABLES),
                        required = True)
    parser.add_argument("--model_level_scores",
                        required = True,
                        help = "an all_*_alignment_scores*.tsv table")
    parser.add_argument("--summary",
                        required = True)
    args = parser.parse_args()

    settings = TABLES[args.table]

    # load the model-level table and correct its p-values within each family
    model_level = model_level_table(args.model_level_scores, args.table)
    model_level["p"] = model_level[settings["p_value"]]
    model_level["q"] = model_level.groupby(settings["family"])["p"].transform(
        benjamini_hochberg
    )

    # summarise over the models of each family and group, and save
    summarise_model_level(
        model_level,
        settings["family"] + settings["groups"],
        settings["statistics"],
    ).to_csv(args.summary, sep = "\t", index = False, float_format = "%.6g")

if __name__ == "__main__":
    main()
