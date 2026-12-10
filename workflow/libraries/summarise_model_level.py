# written with AI assistance: Claude Code, Claude Opus 5.5 (claude-opus-5-5)
# last AI edit: 2026-12-10, see docs/changelog/developers/ for details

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
