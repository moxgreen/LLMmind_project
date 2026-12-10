# 2026-12-10 — changes for users

> *Written with AI assistance (Claude Code). See [`docs/AI_USAGE.md`](../../AI_USAGE.md).*

- New page describing every script of the workflow (documentation)
- Narratives: nearest-neighbour alignment without the two Shapes stories (new_feature, documentation)
- Internal tidy-up of the similarity-type test (refactor)
- Additional tests: every model's result saved, and summary tables renamed (new_feature, refactor, documentation)
- The new page was checked against the code (documentation)
- Main pipeline: summary tables over the models (new_feature, refactor, documentation)
- How to run the additional tests (documentation)
- Corrections after a check of the documentation (documentation)
- The layer-depth test keeps all its results in one folder (refactor, documentation)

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

## 15:15 — Narratives: nearest-neighbour alignment without the two Shapes stories

Kind: new_feature, documentation

The Narratives dependency test now also checks whether the nearest-neighbour alignment (*k* = 5)
of the language models still holds without the two Shapes units, `shapesphysical` and
`shapessocial`, on which the Narratives RSA depends. Rerun the test with

```bash
snakemake -s workflow/additional_tests/narratives_dependencies/Snakefile --use-conda --cores <N>
```

and read the new table `results/tests/narratives_dependencies/leave_out_nearest_neighbours.tsv`.

Result: under Spearman similarity, 14 of the 24 models stay significant after correction without
Shapes (23 with all units), so this result does not rest on Shapes as the RSA does. Under cosine
and Pearson similarity no model was significant after correction with all units, and none is
without Shapes. With fewer units the chance level is higher (about 0.33 instead of 0.29), so
compare the scores with their own null. The other results of the test are unchanged. Details:
`docs/reference/statistics.md`, section 8.

---

## 15:19 — Internal tidy-up of the similarity-type test

Kind: refactor

The similarity-type test now takes the location of the alignment summary table from the same
shared setting as the Narratives dependency test. Nothing changes for users: the test reads the
same file and gives the same results, and there is nothing to rerun.

---

## 15:49 — Additional tests: every model's result saved, and summary tables renamed

Kind: new_feature, refactor, documentation

The additional tests now save the result of every model, not only medians and counts, and their
tables follow one naming rule: `model_level_<name>.tsv` has one row per model, and
`summary_<name>.tsv` summarises it over the models (median, minimum, maximum, number of tests and
how many have p < 0.05 and q < 0.05).

What is new or renamed, in `results/tests/`:

- Narratives dependency test: `model_level_leave_out.tsv` and `summary_leave_out.tsv` (was
  `leave_out.tsv`); `model_level_leave_out_nearest_neighbours.tsv` and
  `summary_leave_out_nearest_neighbours.tsv`; `model_level_restricted_permutations.tsv` (was
  `restricted_permutations.tsv`).
- Duration and length test: `model_level_partial_rsa.tsv` (was `models.tsv`).
- Similarity-type test: `model_level_alignment.tsv` (new) and `summary_alignment.tsv` (was
  `summary.tsv`).

No number changed. Rerun the three tests to get the new files; the old files can then be deleted
(listed in `docs/guides/additional_tests.md`, "Leftover outputs from older versions").

---

## 16:00 — The new page was checked against the code

Kind: documentation

Every description on [`docs/reference/workflow_implementation.md`](../../reference/workflow_implementation.md)
was compared with the script it describes. A few were wrong (for example, the brain-side table
keeps each stimulus's 200 ISC values in one column, not one column per parcel) and are corrected;
many now say more precisely what the script checks and when it stops.

---

## 16:05 — Main pipeline: summary tables over the models

Kind: new_feature, refactor, documentation

The main pipeline now also writes, next to each table in `results/tsv_summaries/`, a summary
table over the models:

- `summary_model_brain_alignment_scores.tsv` (and `_language`, `_vision`): nearest-neighbour
  alignment;
- `summary_spearman_alignment_scores.tsv` (and `_language`, `_vision`): RSA;
- `summary_model_model_alignment_scores.tsv`: model-model alignment, split into language-language,
  vision-vision and language-vision pairs.

Each row is one configuration (dataset, similarity type and, for nearest-neighbour alignment, *k*)
and stimulus type. It gives the median, minimum and maximum score over the models, the median,
minimum and maximum chance level, the number of tests, and how many have p < 0.05 and q < 0.05
after Benjamini-Hochberg correction. The correction is the one used for the asterisks in the plots,
so the counts agree with the figures. Use these tables for counts such as "how many models survive
correction" instead of counting by hand.

To build only these tables without rerunning anything else:

```bash
snakemake results/tsv_summaries/summary_model_brain_alignment_scores.tsv --allowed-rules summarise_alignment_scores --use-conda --cores 1
```

(list the other summary files in the same command to build them too). A full run builds them
automatically.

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

---

## 17:10 — The layer-depth test keeps all its results in one folder

Kind: refactor, documentation

The layer-depth test used to leave four folders (`results/tests/layer_depth_25/` to `_75/`) and
one loose table (`results/tests/layer_depth_model_size_within_family_spearman.tsv`) in
`results/tests/`. Everything now sits in one folder, like the other tests:

- `results/tests/layer_depth/depth_<D>/`: the results of depth D (in percent);
- `results/tests/layer_depth/model_size_within_family_spearman.tsv`: the model-size table of every
  depth and of the last layer.

The existing results were moved there; nothing was recomputed and the numbers are unchanged. The
command to run the test is the same. If you have a copy with the old folders, the running guide
("Leftover outputs from older versions") says how to move them.
