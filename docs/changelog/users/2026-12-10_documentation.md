# 2026-12-10 — changes for users

> *Written with AI assistance (Claude Code). See [`docs/AI_USAGE.md`](../../AI_USAGE.md).*

- New page describing every script of the workflow (documentation)
- The new page was checked against the code (documentation)
- How to run the additional tests (documentation)
- Corrections after a check of the documentation (documentation)

---

## 12:00 — New page describing every script of the workflow

Kind: documentation

There is a new page, [`docs/reference/workflow_implementation.md`](../../reference/workflow_implementation.md),
that explains how the workflow is built. For each part of the pipeline it lists the Snakefile,
says what that part does, and describes each script and rule in a sentence or two. It also
explains how the summary tables are named and what the shared helper modules do. Use it when you
want to find the script that produces a given output, or to see what a script does before you
change it. This description used to be an appendix of the manuscript; it now lives with the code.

Nothing in the pipeline or its results changed.

---

## 16:00 — The new page was checked against the code

Kind: documentation

Every description on [`docs/reference/workflow_implementation.md`](../../reference/workflow_implementation.md)
was compared with the script it describes. A few were wrong (for example, the brain-side table
keeps each stimulus's 200 ISC values in one column, not one column per parcel) and are corrected;
many now say more precisely what the script checks and when it stops.

---

## 16:30 — How to run the additional tests

Kind: documentation

The README and the [additional-tests guide](../../guides/additional_tests.md) now give the plain
Snakemake command for every test, from the project root with the base environment active:

```bash
snakemake -s workflow/additional_tests/<test>/Snakefile --use-conda --cores <N>
```

Add `--forceall` to recompute a test's results even if they are up to date, and
`--resources gpu=1` for the layer-depth test, which needs the GPU. The guide also gives the two
commands that rerun the model-size analysis at every depth.

---

## 17:00 — Corrections after a check of the documentation

Kind: `documentation`

The documentation was checked against the code and the results, and five small errors were
fixed:

- The README now says which column holds the model-level p-value in each summary table:
  `model_level_empirical_p_value` in the two alignment tables, `empirical_upper_tail_p_value` in
  the Spearman table.
- The README's repository layout lists every reference page.
- The study overview now names the same code version as the running guide, `2ad6172`.
- The study overview's list of numbers that no rule rebuilds is up to date: the Nature Stories
  story boundaries are now computed by the workflow, and the BOS-token check is listed.
- The running guide's change history is in date order.
