# written with AI assistance: Claude Code, Claude Opus 5.5 (claude-opus-5-5)
# last AI edit: 2026-12-16, see docs/changelog/developers/ for details
import pandas as pd

def model_level_table(path, table):
    """
    One row per model (or model pair) of an all_*_alignment_scores*.tsv table, with one
    column per statistic; nearest-neighbour tables also get the enrichment, the observed
    overlap over the mean of the relabelled overlaps.
    """
    # one row per model (or model pair), with one column per statistic
    scores = pd.read_csv(path, sep = "\t")
    index = [
        column
        for column in scores.columns
        if column not in ["statistic", "value"]
    ]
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
            for pair in zip(
                model_level["stimuli_type_1"],
                model_level["stimuli_type_2"],
            )
        ]

    # the enrichment of the nearest-neighbour tables
    if table != "spearman":
        model_level["enrichment"] = (
            model_level["observed_average_alignment_score"]
            /model_level["empirical_null_mean_alignment_score"]
        )

    return model_level

def summarise_model_level(model_level, keys, statistics):
    """
    One row per group of `keys` of a model-level table (one row per model, with columns p
    and q): the median, minimum and maximum of each statistic over the models, the number
    of tests (non-empty p) and the tests with p < 0.05 and q < 0.05.
    """
    aggregations = {
        f"{name}_{statistic}": (statistic, function)
        for statistic in statistics
        for name, function in [
            ("median", "median"),
            ("minimum", "min"),
            ("maximum", "max"),
        ]
    }

    return (
        model_level.groupby(keys, sort = False)
        .agg(
            **aggregations,
            tests = ("p", "count"),
            tests_p05 = ("p", lambda p: int((p < 0.05).sum())),
            tests_q05 = ("q", lambda q: int((q < 0.05).sum())),
        )
        .reset_index()
    )
