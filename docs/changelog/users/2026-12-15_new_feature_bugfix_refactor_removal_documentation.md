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
- New test: does NSD improve when the brain response is read a few seconds later? (new feature, documentation)
- New documentation check, and generated dataset and model tables (new feature, documentation)
- Shapes checks: what else sets the two Shapes tasks apart (new feature, documentation)
- The `milkywaysynonyms` scans have a TR of 1.52 s (bugfix, documentation)
- Two details of the story-window check documented (documentation)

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

---

## 14:25 — New test: does NSD improve when the brain response is read a few seconds later?

Kind: new feature, documentation

The brain's blood-flow response to an image peaks about 5 s after the image appears, but the
pipeline reads NSD's response in the first 4 s, which mostly holds the response to the images
before. The new hemodynamic shift test reads the response 1, 2, 3 and 4 volumes (1.3 to 5.3 s)
later and recomputes how well each vision model aligns with the brain, without changing the main
results.

Run it on node5 (the first step takes about a day):

```bash
snakemake -s workflow/additional_tests/hemodynamic_shift/Snakefile --use-conda --cores 4
```

The shifts are set in `config/hemodynamic_shift.yaml`. The results are in
`results/tests/hemodynamic_shift/`: `model_level_hemodynamic_shift.tsv` gives, for every model,
similarity type and neighbourhood size, on the whole cortex and on the visual region, the
alignment at each shift; `summary_hemodynamic_shift.tsv` summarises it over the models and counts
the models that improve. Shift 0 is the main pipeline's window, and the test stops if it does not
give the published values. Details: the additional-tests guide, section 11.

---

## 14:30 — New documentation check, and generated dataset and model tables

Kind: new feature, documentation

A new command writes the dataset counts and checks the documentation:

```bash
snakemake -s workflow/documentation_checks/Snakefile --use-conda --cores 1 --forceall
```

It writes `results/tsv_summaries/dataset_counts.tsv`, rewrites the dataset-count and model tables
of the study overview from the manifests and the config (do not edit them by hand), checks that
the parameter table matches the config, and checks every link of the documentation. It stops
with a list of what is wrong. The model table now has one row per model. The new counts corrected
one value: not every NSD image is seen by all 8 subjects, but by 4 to 8. Details: the running
guide, "Checking the documentation".

---

## 15:10 — Shapes checks: what else sets the two Shapes tasks apart

Kind: new feature, documentation

The Shapes checks now also look at how the two Shapes tasks differ from the other 16 apart from
their content, reproducing and extending a collaborator's one-off checks:

- **Time window.** Their story starts only 49.5 s into the scan, after an introduction; on the
  story alone their mean ISC is lower (0.168 → 0.137 and 0.201 → 0.175), while the other tasks
  change little.
- **Participants.** About half of the subjects watched the animation before hearing the story.
- **Acquisition.** They are the only tasks scanned with their scanner protocol; a new table lists
  every task's scanner, site and period, checked against the scan files.
- **Brain profile.** Much of their extra visual ISC comes from the part before the story.

So the Shapes tasks' distance from the others in the brain cannot be put down to their content
alone. Results: the statistics reference, section 8, "What else sets the Shapes tasks apart". Run
the test as before (additional-tests guide, section 7); the new tables are in
`results/tests/shapes_checks/` (`story_window/`, `time_window/`, `participants/`, `task_table/`,
`isc_profile/`).

---

## 15:15 — The `milkywaysynonyms` scans have a TR of 1.52 s

Kind: bugfix, documentation

The 17 scans of the `milkywaysynonyms` version of Narratives were taken every 1.52 s, not every
1.5 s like the others. The duration and length test now uses 1.52 s for them, so that story
lasts 7.52 min instead of 7.43 min. The results barely change: the duration-controlled RSA is
0.423 / 0.467 / 0.549 instead of 0.424 / 0.468 / 0.549, with still all 24 models significant.
The main results do not use the TR. The manuscript quotes the old numbers in the supplementary
material.

---

## 15:45 — Two details of the story-window check documented

Kind: documentation

The Shapes section of the statistics reference now says two things about the ISC computed on the
story window alone. First, the dataset authors also left out the first 6 volumes of each story,
and this check does not, so its values are close to theirs but not identical. Second, two Milky Way
subjects started their story a few seconds earlier than the others, so their window starts 4–5
volumes late, as in the authors' own analysis. No result changes.
