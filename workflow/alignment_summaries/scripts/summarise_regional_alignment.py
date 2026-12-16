# written with AI assistance: Claude Code, Claude Opus 5.5 (claude-opus-5-5)
# last AI edit: 2026-12-16, see docs/changelog/developers/ for details
import argparse

import pandas as pd

from libraries.compute_statistics import benjamini_hochberg
from libraries.summarise_model_level import model_level_table

# one Benjamini-Hochberg family: the models of one class in one configuration
FAMILY = ["dataset", "stimuli_type", "similarity_type", "number_of_neighbours"]

def corrected_enrichment(path):
    # the enrichment and q-value of each model and configuration, correcting within each
    # model class
    model_level = model_level_table(path, "model_brain")
    model_level["q"] = model_level.groupby(FAMILY)[
        "model_level_empirical_p_value"
    ].transform(benjamini_hochberg)

    return model_level[FAMILY + ["model", "enrichment", "q"]]

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--whole_cortex_scores",
                        required = True,
                        help = "all_model_brain_alignment_scores.tsv")
    parser.add_argument("--regions",
                        nargs = "+",
                        required = True,
                        help = "the region names, in the order of --region_scores")
    parser.add_argument("--region_scores",
                        nargs = "+",
                        required = True,
                        help = "all_model_brain_alignment_scores_<region>.tsv, one per region")
    parser.add_argument("--summary",
                        required = True)
    args = parser.parse_args()

    # load the whole-cortex results
    whole_cortex = corrected_enrichment(args.whole_cortex_scores)

    # compare each region with the whole cortex over the configurations tested in the region
    summaries = []
    for region, path in zip(args.regions, args.region_scores):
        both = whole_cortex.merge(
            corrected_enrichment(path),
            on = FAMILY + ["model"],
            suffixes = ("_whole_cortex", "_region"),
        )
        both["region_higher"] = (
            both["enrichment_region"] > both["enrichment_whole_cortex"]
        )
        summary = (
            both.groupby(["dataset", "stimuli_type"], sort = False)
            .agg(
                configurations = ("model", "count"),
                median_enrichment_whole_cortex = ("enrichment_whole_cortex", "median"),
                median_enrichment_region = ("enrichment_region", "median"),
                tests_q05_whole_cortex = (
                    "q_whole_cortex",
                    lambda q: int((q < 0.05).sum()),
                ),
                tests_q05_region = ("q_region", lambda q: int((q < 0.05).sum())),
                share_region_higher = ("region_higher", "mean"),
            )
            .reset_index()
        )
        summary.insert(2, "region", region)
        summaries.append(summary)

    # save
    pd.concat(summaries).to_csv(
        args.summary,
        sep = "\t",
        index = False,
        float_format = "%.6g",
    )

if __name__ == "__main__":
    main()
