# 2026-12-15 — changes for users

> *Written with AI assistance (Claude Code). See [`docs/AI_USAGE.md`](../../AI_USAGE.md).*

- RSA p-values now count relabellings that reach exactly the observed value (bugfix, documentation)
- The duration and length test counts them too (bugfix, documentation)
- Tidying in the similarity-type test (refactor)
- RSA p-values of Caption Scene and NSD recomputed (bugfix, documentation)
- Written reports kept in `results/` are now saved in git (documentation)
- Check: no result changes from not significant to significant, or back (documentation)
- The copy of the results from before the correction is deleted (removal, documentation)
- The written report of the model-dependence test is deleted (removal, documentation)

---

## 06:30 — RSA p-values now count relabellings that reach exactly the observed value

Kind: bugfix, documentation

**What was wrong.** The RSA p-value is the share of relabellings whose coefficient is at least as
large as the observed one. With few stimuli a relabelling can give exactly the observed
coefficient. Because of rounding in the computer's arithmetic, the pipeline counted such a
relabelling in some cases and not in others, so some p-values were slightly too small.

**What changed.** These relabellings are now always counted. The RSA test of Narratives and
Nature Stories was recomputed, in the main results and in the layer-depth test.

**What it means for the results.**

- Coefficients, null means and null standard deviations are the same as before.
- Per model: only Nature Stories p-values changed, by at most 0.0004. No family gained or lost a
  model with p < 0.05 or q < 0.05, at any depth, in either brain region, with any similarity type.
- Per story or task: these p-values changed more, because one story has few values to compare:
  by up to 0.016 on Nature Stories and 0.006 on Narratives. If the manuscript quotes any of them,
  they must be read again from the result files.
- Caption Scene and NSD were not recomputed (it takes about 12 CPU-hours): with 1000 stimuli a
  model's coefficient cannot be reached exactly by a relabelling in practice. A few of their
  per-stimulus p-values may be 0.0001 too small.

**Where the old results are.** Every file that was replaced is kept, with the same folder
structure, in `results/archive/2026-12-15_rsa_before_tie_correction/`; its `README.md` says how to
put the files back. The guide `docs/guides/running_and_troubleshooting.md` (section 6, "Archived
results") describes the folder.

**Also today.** The model-dependence test was run through Snakemake for the first time and gave
exactly the tables produced by hand the day before. Its report,
`results/tests/model_dependence/REPORT.md`, was updated to the corrected p-values.

---

## 06:40 — The duration and length test counts them too

Kind: bugfix, documentation

The test that checks whether story duration or length explains the RSA results had the same
flaw in three of its four comparisons. It is corrected and was run again, on all stories and
on Narratives without the Shapes tasks. Only the p-values of the association between a model's
similarity structure and story duration moved, by at most 0.0003; none was or became
significant after correction, and the conclusions of the test are the same.

---

## 06:57 — Tidying in the similarity-type test

Kind: refactor

The similarity-type test wrote its own copy of the small tolerance used when a relabelling
reaches exactly the observed value. It now takes the value from the one place where the project
defines it. Nothing changes in the results: the test gives exactly the same tables as before, and
there is nothing to run again.

---

## 07:35 — RSA p-values of Caption Scene and NSD recomputed

Kind: bugfix, documentation

The RSA test of Caption Scene and NSD was run again with the corrected counting, so all RSA
results of the project are now computed in the same way. Nothing changes for the models: every
per-model coefficient, p-value and figure is the same as before. Among the 312,000 per-stimulus
tests, 105 have a p-value 0.0001 higher, and none changes side of 0.05. The earlier files are
kept in `results/archive/2026-12-15_rsa_before_tie_correction/`.

If you need to run the RSA step again: it is fastest with one thread per job (set
`OMP_NUM_THREADS=1`) and many jobs side by side; see the running guide, section 6.

---

## 09:15 — Written reports kept in `results/` are now saved in git

Kind: documentation

The results folder is not saved in git, because it is large and can be rebuilt. Written
documents that live there, such as the report of the model-dependence test and the note that
explains an archive, are now an exception: any Markdown file (`.md`) under `results/` is saved
with the project and keeps its history. To have a new report versioned, write it as a `.md`
file; nothing else is needed.

---

## 09:50 — Check: no result changes from not significant to significant, or back

Kind: documentation

After this morning's correction of the RSA p-values, every result table was compared with its
earlier copy. The p-values rose slightly, but no test moved across 0.05, before or after the
correction for multiple testing, in the main results, at any layer depth, or in the additional
tests. Counts of significant models, and the RSA coefficients, are therefore the same as before.
The earlier files are needed only to look up an old p-value.

---

## 10:00 — The copy of the results from before the correction is deleted

Kind: removal, documentation

The folder `results/archive/2026-12-15_rsa_before_tie_correction/`, which kept the RSA results
as they were before this morning's correction, is deleted. It differed from the current results
only in slightly smaller p-values and changed no count of significant results, so nothing
reported depends on it. If an old p-value is ever needed, the old results can be rebuilt
exactly (see the running guide, section 6, "Archived results").

---

## 10:08 — The written report of the model-dependence test is deleted

Kind: removal, documentation

`results/tests/model_dependence/REPORT.md` is gone. Its tables were the test's own result tables
in another layout, and its explanations were already in the statistics reference (section 8,
"Dependence between the models of a family") and the additional-tests guide. The few details
found only in the report, how the test's random relabellings were checked against the main
results, are now in the statistics reference. For the numbers, read the test's tables in
`results/tests/model_dependence/`.
