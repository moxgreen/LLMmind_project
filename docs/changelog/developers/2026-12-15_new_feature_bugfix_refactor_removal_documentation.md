# 2026-12-15 — developer changelog

> *Written with AI assistance (Claude Code). See [`docs/AI_USAGE.md`](../../AI_USAGE.md).*

- RSA test counts relabelled coefficients equal to the observed one (bugfix, documentation)
- Duration and length test counts them too (bugfix, documentation)
- Similarity-type test uses the shared tie tolerance (refactor)
- RSA test of Caption Scene and NSD recomputed with the corrected script (bugfix, documentation)
- Markdown files under `results/` are tracked in git (documentation)
- Check: the tie correction changes no count of significant results (documentation)
- RSA archive from before the tie correction deleted (removal, documentation)
- Written report of the model-dependence test deleted (removal, documentation)
- Hemodynamic shift test for NSD (new feature, documentation)
- Documentation check: dataset counts, generated tables, parameters and links (new feature, documentation)
- Shapes checks: time window, participants, task table and ISC profile (new feature, documentation)
- Duration controls use the 1.52 s TR of `milkywaysynonyms` (bugfix, documentation)
- Story window: the release's 6-volume trim and two Milky Way subjects documented (documentation)

---

## 06:30 — RSA test counts relabelled coefficients equal to the observed one

Kind: bugfix, documentation

The empirical p-value is (*b* + 1)/(*N* + 1) with *b* the number of relabellings whose statistic
is at least the observed one. The RSA script compared two floating-point dot products exactly
(`model_coefficient >= observed_model_coefficient`, and the same per concept), so a relabelled
coefficient equal to the observed one in exact arithmetic, which differs from it by about 10⁻¹⁶
in either direction, was counted in some relabellings and not in others.

Code:

- `workflow/libraries/relabelled_rsa.py`: new constant `RSA_TIE_TOLERANCE = 1e-12`.
- `workflow/spearman_alignment/scripts/compute_spearman_alignment_with_empirical_p_value.py`:
  imports the constant; the model-level and the concept-level comparison are now
  `coefficient >= observed - RSA_TIE_TOLERANCE`.
- `workflow/additional_tests/narratives_dependencies/scripts/narratives_dependencies.py`:
  `test_units()` uses the constant (its comparison was exact); `restricted_tests()` uses it in
  place of its own `1e-12`.
- `workflow/additional_tests/model_dependence/scripts/model_dependence.py`: its own
  `RSA_TIE_TOLERANCE = 1e-9` is removed in favour of the library's; `published_p_values()` now
  requires each published p-value to equal the recomputed one within `PUBLISHED_TOLERANCE`,
  instead of lying between the values without and with ties.

The tolerance is `1e-12` because two different coefficients of *m* values differ by at least
0.25/(*m*(*m*² − 1)/12): 1.8 × 10⁻⁵ for the 55 pairs of Nature Stories, but 3 × 10⁻⁹ for the 999
values of a concept of the 1000-stimulus datasets, too close to `1e-9`.

Results recomputed with the project's Snakemake (the rule's shell text is unchanged, so its jobs
were forced with `-f` on their output files, `--allowed-rules` keeping every other rule out):

- main run: `compute_spearman_alignment_with_empirical_p_value` for Narratives and Nature Stories,
  whole brain and language region, three similarity types (288 jobs), then
  `aggregate_all_spearman_alignment_scores` (2 jobs) and the 16 jobs Snakemake marked as outdated
  (`plot_spearman_alignment` 12, `plot_similarity_comparison_spearman_lineplot` 2,
  `summarise_alignment_scores` 2);
- each of the four layer-depth runs (`results/tests/layer_depth/depth_<D>/`): the same 288 jobs
  and the 2 aggregation jobs, run in the depth's directory with the options of `run_layer_depth`;
  the outer layer-depth workflow then has nothing to do;
- additional tests `narratives_dependencies`, `duration_length_controls`, `shapes_checks` (they
  read the RSA summary table) and `model_dependence` (forced).

What changed in the results (compared file by file with the archived copies):

- coefficients, null means and null SDs: nothing, in any file;
- model level: only Nature Stories p-values, in 27 of the 144 tests of the main run and 118 of
  the 576 of the depth runs, by at most 0.0004; in none of the 30 Benjamini-Hochberg families
  (5 runs × 2 regions × 3 similarity types) does the number of models with p < 0.05 or q < 0.05
  change; Narratives model-level p-values are unchanged (no ties with 153 pairs);
- concept level: p-values rose in 1489 of 1584 Nature Stories tests and 1959 of 2592 Narratives
  tests of the main run (similar shares at each depth), by up to 0.016 and 0.006;
- summary tables: `all_spearman_alignment_scores{,_language}.tsv` differ only in the count and
  p-value rows of Nature Stories; `summary_spearman_alignment_scores{,_language}.tsv` are
  unchanged;
- tests: `narratives_dependencies/model_level_leave_out.tsv` (1434 of 6984 p-values, at most
  0.0009; `summary_leave_out.tsv` unchanged), the published p and q of Nature Stories in
  `duration_length_controls/model_level_partial_rsa.tsv`, the Nature Stories RSA p and q of the
  `model_dependence` tables (27 and 31 rows); `shapes_checks` unchanged.

Not recomputed: the RSA test of Caption Scene and NSD (312 jobs, about 12 CPU-hours). At model
level their coefficients cannot tie in practice (499,500 pairs), and `model_dependence` confirms
that the published Spearman-similarity p-values equal those of the recomputed null; at concept
level a few p-values may be 0.0001 too small.

`duration_length_controls.py` had the same exact comparison in `p_value()` (three calls); it was
not part of the approved change and was corrected later the same day (section 06:40).

The files as they were are in `results/archive/2026-12-15_rsa_before_tie_correction/` (same
relative paths, `SHA256SUMS`, a `README.md`): the RSA outputs and summary tables of the two
datasets in the main run and the four depth runs, the 28 regenerated figures and summary tables,
and the outputs of the four tests.

Documentation: `docs/reference/statistics.md` (section 6, new paragraph "Ties in the RSA test";
section 8, dependence between the models of a family), `docs/guides/additional_tests.md`
(section 10), `docs/reference/workflow_implementation.md` (section 7 and the library note),
`docs/guides/running_and_troubleshooting.md` (section 6, new subsection "Archived results"),
`results/tests/model_dependence/REPORT.md` (Nature Stories RSA rows and the passages on ties),
`docs/AI_USAGE.md`.

### Context

- Request: I. Molineris asked to record the problem (TODO P13) and then to solve it; during the
  work they asked to keep the results being overwritten, then to continue archiving every file
  before it is overwritten, and to use more processors (32 of the machine's 128).
- Files changed: the four code files above, the documentation pages listed, the changelogs of the
  day, and the results listed.
- Verified before any result was overwritten: the corrected script, run into a temporary folder
  on Nature Stories (whole brain, 72 tests), gives counts equal to those of an independent
  computation that counts ties (the library's `relabelled_coefficients()` with the tolerance),
  and every other column equal to the existing files.
- Verified on Narratives and Nature Stories (three similarity types, both regions, 288 tests):
  86 relabellings within 10⁻¹² of the observed coefficient (largest distance 1.1 × 10⁻¹⁶), all in
  Nature Stories, and none between 10⁻¹² and 10⁻⁶.
- Verified after the reruns: every recomputed file differs from its archived copy only in
  `number_of_null_scores_at_least_as_large` and `empirical_upper_tail_p_value`, and no count
  decreased; `model_dependence` passes with the strict equality check on all 30 families;
  the RSA p-values of Narratives without Shapes are the same in `narratives_dependencies` and
  `model_dependence` for all 24 models (before, `gemma_2b` differed by one count).
- Verified: no p-value that changed is quoted in the documentation (searched with four or more
  decimals); the dependence table of `statistics.md` is unchanged at the digits shown.
- Also on this day, before the correction: the `model_dependence` test was run for the first time
  with the project's Snakemake (16 jobs) and reproduced byte for byte the tables that had been
  produced on 2026-12-14 by running the rule's commands by hand.
- Not done: the manuscript's numbers were not touched.

---

## 06:40 — Duration and length test counts them too

Kind: bugfix, documentation

`workflow/additional_tests/duration_length_controls/scripts/duration_length_controls.py`:
`p_value()` now compares `null >= observed - RSA_TIE_TOLERANCE` (imported from
`relabelled_rsa.py`); before, three of its four calls compared exactly and the fourth
subtracted its own `1e-12`, which is removed. Reruns, forced because the rules do not track the
script: `duration_length_controls` (`--forceall`) and `shapes_duration_length_controls` of the
`shapes_checks` test (`--forcerun`).

Changed values, all in `model_level_partial_rsa.tsv`: `model_duration_p` in 31 of 144 rows (at
most +0.0003) and `model_duration_q` in 24 for the two story datasets; 5 of 72 and 1 of 72 (at
most +0.0001) for Narratives without the Shapes tasks. The partial-RSA columns, `stimuli.tsv`,
`brain_duration.tsv` and `mean_isc_associations.tsv` are unchanged, and so is every count of
models with p < 0.05 or q < 0.05.

Documentation: `docs/reference/statistics.md` (section 6), `docs/guides/additional_tests.md`,
`docs/reference/workflow_implementation.md`, `docs/AI_USAGE.md`, the archive's `README.md`.

### Context

- Request: I. Molineris asked what the script affects and then to make the change for real
  instead of measuring it in a temporary copy.
- Files changed: the script, the documentation pages listed, the changelogs of the day, and the
  two `model_level_partial_rsa.tsv` tables.
- Verified: a patched copy of the script, run into a temporary folder before the change, gave
  the same eight tables as the real runs (`diff`); against the archived tables of 2026-12-14
  only `published_p`, `published_q` (from the pipeline correction), `model_duration_p` and
  `model_duration_q` differ.
- Verified: no changed value is quoted in the documentation.
- The tables overwritten here are those written earlier the same day; the versions of
  2026-12-14 are in `results/archive/2026-12-15_rsa_before_tie_correction/`.

---

## 06:57 — Similarity-type test uses the shared tie tolerance

Kind: refactor

`workflow/additional_tests/similarity_type_check/scripts/similarity_type_check.py`: `score()`
compared the relabelled mean alignment scores with `null >= observed - 1e-12`; the literal is
replaced by `RSA_TIE_TOLERANCE`, imported from `workflow/libraries/relabelled_rsa.py`, so the
value is defined once in the project. Same value, no change of behaviour; the test was not rerun
in place. The rule's shell text is unchanged, so Snakemake does not mark its outputs as outdated.

Documentation: `docs/reference/statistics.md` (section 6, "Ties in the RSA test"),
`docs/reference/workflow_implementation.md` (library note), `docs/AI_USAGE.md`. The day's two
changelog files are renamed to `2026-12-15_bugfix_refactor_documentation.md`, and the references
to the old name are updated (`docs/AI_USAGE.md`, the archive's `README.md`).

### Context

- Request: I. Molineris asked to correct the duplicated `1e-12`, found while checking which
  tests compare floating-point statistics for a note in the manuscript's supplement.
- Files changed: the script, the documentation pages listed, the changelogs of the day.
- Verified: the edited script, run into a temporary folder with the rule's command, gives the
  three tables of `results/tests/similarity_type_check/` byte for byte (`cmp`).

---

## 07:35 — RSA test of Caption Scene and NSD recomputed with the corrected script

Kind: bugfix, documentation

No code change. The 312 jobs of `compute_spearman_alignment_with_empirical_p_value` for
`caption_scene` and `nsd_data` (whole brain, language and vision regions; 624 files) were forced
by naming their output files with `-f --allowed-rules`, with `--cores 64` and
`OMP_NUM_THREADS=1` (29 min 40 s). After this run every RSA output file under `results/` is
written by the script that uses `RSA_TIE_TOLERANCE`.

What changed in the files:

- model level: nothing, in any of the 312 files;
- concept level: `number_of_null_scores_at_least_as_large` is one higher, and the p-value
  0.0001 higher, in 105 of 312,000 tests (Caption Scene whole brain 32 of 114,000, language
  region 20 of 72,000, vision region 10 of 42,000; NSD whole brain 25 of 42,000, vision region
  18 of 42,000); no count decreased, no test crosses p = 0.05, every other column is identical;
- the three `all_spearman_alignment_scores` tables hold only model-level rows and are unchanged
  (Snakemake did not rebuild them);
- `plot_spearman_alignment` was outdated for 15 dataset and similarity combinations and was run
  again: its 30 figures are byte-identical to the previous ones.

Archived before being overwritten, in `results/archive/2026-12-15_rsa_before_tie_correction/`:
the 624 RSA files, the two vision summary tables and the 30 figures; `SHA256SUMS` and the
archive's `README.md` are updated.

Timing, measured on one Caption Scene job cut to 300 relabellings: 9.3 s with the session's
`OMP_NUM_THREADS=8` (51 s of CPU time) against 5.1 s with one thread (5.0 s of CPU time), with
identical output files; hence 64 single-threaded jobs.

Documentation: `docs/reference/statistics.md`, `docs/guides/running_and_troubleshooting.md`
(section 6: archive contents, timing of the RSA rule), `results/tests/model_dependence/REPORT.md`
(caveat 2), the archive's `README.md`.

### Context

- Request: I. Molineris asked to recompute Caption Scene and NSD as well, with 64 processors.
- Files changed: the documentation pages listed and the changelogs of the day; no code.
- Verified: every recomputed file compared with its archived copy, column by column; final dry
  runs of the main workflow and of the additional tests.

---

## 09:15 — Markdown files under `results/` are tracked in git

Kind: documentation

`.gitignore`: the rule `results/` is replaced by `results/**`, `!results/**/` and
`!results/**/*.md`, placed above `.snakemake/` and `logs/` so that those two still hide
everything inside the working folders of the layer-depth runs. Git cannot re-include a file
below an ignored directory, hence the directories are re-included and their contents ignored
file by file. Three files become tracked: `results/tests/model_dependence/REPORT.md`,
`results/archive/2026-12-15_rsa_before_tie_correction/README.md` and the archived report of
2026-12-14 in the same archive. `SHA256SUMS` (870 kB, generated) and all result files stay
untracked. `git status` still takes 0.2 s.

Documentation: `README.md` (repository layout), `docs/guides/running_and_troubleshooting.md`
(section 6), `docs/AI_USAGE.md`.

### Context

- Request: I. Molineris asked to bring written documents such as `REPORT.md` into git even
  though they are under `results/`.
- Files changed: `.gitignore`, the documentation pages listed, the changelogs of the day.
- Verified with `git check-ignore -v`: a result table, a file and a Markdown file under a depth
  run's `.snakemake/` and `logs/` are ignored; a Markdown file anywhere else under `results/`
  is not. `git status --untracked-files=all` lists exactly the three files above.

---

## 09:50 — Check: the tie correction changes no count of significant results

Kind: documentation

Every table archived in `results/archive/2026-12-15_rsa_before_tie_correction/` was compared
with its current version, column by column:

- `tsv_summaries/all_spearman_alignment_scores{,_language}.tsv` of the main run and of the four
  layer-depth runs: in all 75 (dataset, similarity type) families, Benjamini-Hochberg q-values
  were recomputed with `benjamini_hochberg()` from the old and the new p-values; the numbers of
  models with p < 0.05 and with q < 0.05 are identical in every family. Largest change: p
  +0.0004, q +0.0008, both on Nature Stories;
- additional tests: `narratives_dependencies/model_level_leave_out.tsv`,
  `duration_length_controls/model_level_partial_rsa.tsv` (and its `shapes_checks` copy) and the
  `model_dependence` tables change only in p, q and the Simes, median and maximum p of the
  summaries, with the same number of values below 0.05 in each column; the other 56 archived
  tables are byte-identical to the current ones.

Since the correction only raises p-values and a Benjamini-Hochberg q-value cannot fall when a
p-value rises, equal counts mean that no single test crossed 0.05. The tie count of the
model-level test on Nature Stories (whole brain, main run) was also recomputed from the
relabelling stream: 47 tied relabellings in 36 of the 72 tests; the exact comparison counted 24
(8 bit-identical, 16 rounded up) and missed 23, which reproduces the archived and the current
`number_of_null_scores_at_least_as_large` of every test.

Documentation: `docs/reference/statistics.md` (section 6, "Ties in the RSA test"),
`docs/guides/running_and_troubleshooting.md` (section 6, "Archived results").

### Context

- Request: J. Salvalaggio asked which reported numbers have to change after the tie correction,
  before deciding whether `results/archive/` can be deleted.
- Files changed: the two documentation pages listed and the changelogs of the day; no code.
- Verified: scratch scripts (removed afterwards) comparing the archived and current tables and
  recounting the ties; the manuscript reports RSA results only as counts of significant tests,
  which all match.

---

## 10:00 — RSA archive from before the tie correction deleted

Kind: removal, documentation

`results/archive/2026-12-15_rsa_before_tie_correction/` (113 MB: the RSA files, summary tables,
figures and test tables as they were before the tie correction, with `SHA256SUMS` and a
`README.md`) is deleted, and its two tracked files, the archive's `README.md` and the archived
`results/tests/model_dependence/REPORT.md` of 2026-12-14, are removed from git. No rule or
script read the folder. The check of 09:50 showed that it differs from the current results only
in p-values, q-values and tie counts, with no count of significant results changed; the old
files can be rebuilt with the RSA script of commit `992244a` and the configured `random_seed`.
The earlier entries of this file that name the archive are kept as they are.

Documentation: `docs/guides/running_and_troubleshooting.md` (section 6, "Archived results": no
archive kept at present, how to rebuild the old RSA results), `results/tests/model_dependence/REPORT.md`
(the sentence that pointed to the archive; attribution line brought to the current format),
`docs/AI_USAGE.md` (row of the archive's `README.md` removed, changelog rows renamed).

### Context

- Request: J. Salvalaggio asked whether `results/archive/` can be deleted safely, then to update
  the documentation first.
- Files changed: the documentation listed, the changelogs of the day (renamed to add `removal`);
  no code.
- Verified: `grep` over the workflow, configs and documentation finds no reader of
  `results/archive/`; the remaining mentions are in dated changelog and Changes entries.

---

## 10:08 — Written report of the model-dependence test deleted

Kind: removal, documentation

`results/tests/model_dependence/REPORT.md` (1091 lines, written on 2026-12-14 and updated this
morning) is deleted with `git rm`. Its tables were the test's three TSV files
(`model_level_model_dependence.tsv`, `summary_model_dependence.tsv`, `null_correlations.tsv`)
reformatted, and its methods, settings, run time and outputs were already in
`docs/reference/statistics.md` (section 8, "Dependence between the models of a family") and
`docs/guides/additional_tests.md` (section 10). What was only in the report moves to
`statistics.md`, section 8:

- the checks of the nulls: the saved nearest-neighbour nulls of three Caption Scene models,
  recomputed with the seed, equal in all 10,000 relabellings; the recomputed RSA nulls
  reproducing the published null mean and SD of the 100 final-layer tests; the results without
  Shapes equal to the `shapes_checks` and `narratives_dependencies` tables;
- the null of the counts uses rank/*N* as a relabelling's p-value, not (*b* + 1)/(*N* + 1).

The sentence giving the date of the table's numbers now says 2026-12-15; the table itself was
checked against the current `summary_model_dependence.tsv` and `null_correlations.tsv` and is
unchanged. Not carried over: the report's notes on the session that produced it (two deviations
from the request: the test lives in `workflow/additional_tests/model_dependence/` instead of a
top-level `dependence_check/` folder, and two helpers moved into shared libraries), its git
state, and its count of RSA ties on Nature Stories ("19 in all, of which the pipeline counted
5"), which was wrong: the 19 are the tests with a missed tie; there are 47 ties in 36 tests, of
which the exact comparison counted 24 (entry of 09:50).

Documentation: `docs/reference/statistics.md`, `docs/guides/running_and_troubleshooting.md`
(section 6: only an archive's `README.md` is named as a versioned Markdown file under
`results/`), `docs/AI_USAGE.md` (row removed).

### Context

- Request: J. Salvalaggio asked to bring the report into line with the rest of the
  documentation, check that everything in it that still matters is found elsewhere, and delete
  it if safe.
- Files changed: the documentation listed, the changelogs of the day; no code.
- Verified: section by section against `statistics.md` and the guide; the final-layer table of
  `statistics.md` compared with the current summary and correlation tables; no rule, script or
  living document refers to `REPORT.md`; the project's Snakemake dry run of
  `workflow/additional_tests/model_dependence/Snakefile` has nothing to do.

---

## 14:25 — Hemodynamic shift test for NSD

Kind: new feature, documentation

New additional test `hemodynamic_shift`: the NSD model-level alignment of every vision model with
the stimulus windows shifted by 0–4 volumes after the onset, on the whole cortex and the visual
region. No main-pipeline code or setting changes.

- `config/hemodynamic_shift.yaml` (new): `shifts_volumes: [0, 1, 2, 3, 4]`.
- `workflow/additional_tests/hemodynamic_shift/Snakefile` (new): `DATASET = "nsd_data"`;
  - `write_hemodynamic_shift_parcel_manifest` (`run:`): the main
    `parcel_extraction_manifest.tsv` with `end_vol` and `n_vols` raised by `max(shifts_volumes)`
    and `parcel_time_series` moved from `results/mind/nsd_data/parcels/` to
    `results/tests/hemodynamic_shift/parcels/`;
  - `extract_hemodynamic_shift_parcels`: the main `assemble_nsd_bold.py`, unchanged, with the main
    rule's parameters, in `../../dataset_processing/nsd_data_dataset/envs/nsd_data_dataset_processing_environment.yaml`
    (same file content, so Snakemake reuses the built environment);
  - `hemodynamic_shift`: `scripts/hemodynamic_shift.py` in the numeric environment.
- `workflow/additional_tests/hemodynamic_shift/scripts/hemodynamic_shift.py` (new): per shift,
  slices `[shift:shift + window]` (window = `n_vols − max(shifts)`) of every presentation, sorted
  by stimulus, subject and repetition as the main ISC manifest; `average_repeats_by_subject()` and
  `compute_leave_one_out_isc()` per stimulus, in the concept order of
  `results/mind/nsd_data/isc_dataframe.parquet`; the visual region as the 1-based parcels of
  `atlas: regions: vision`; `compute_blockwise_topk_from_embeddings()` at the largest *k*, sliced
  with `slice_top_k_neighbours()`; `compute_alignment_scores()` against
  `read_nearest_neighbours()` of the main model files; `require_published()` stops if shift 0
  differs from `observed_average_alignment_score` of `all_model_brain_alignment_scores.tsv` /
  `_vision.tsv` by more than `TOLERANCE = 1e-6`. Writes `model_level_hemodynamic_shift.tsv` (wide,
  `alignment_shift_<s>`) and `summary_hemodynamic_shift.tsv` (median/minimum/maximum over models,
  `models`, `models_above_shift_0`, per brain region, similarity type, *k* and shift).

Documentation: `docs/guides/additional_tests.md` (section 11, table row),
`docs/reference/fmri_preprocessing.md` ("Limitation: the hemodynamic delay"),
`docs/reference/workflow_implementation.md` (section 8), `docs/reference/study_overview.md`
(section 6), `README.md` (layout), `docs/AI_USAGE.md`.

### Context

- Request: J. Salvalaggio asked for a test of the hemodynamic delay that uses the main pipeline
  as it is (no betas), shifts of 1–4 volumes, only the alignment, one TSV with the alignment at
  each shift per dataset, model and *k*, in the layout of the other tests, starting with NSD.
- Files changed: the three new files and the documentation listed.
- Verified: the script run on the main pipeline's own parcels with `--shifts_volumes 0`
  reproduces all 252 published values (14 models × 3 similarity types × 3 *k* × 2 brain regions)
  within 10⁻⁶, in 5 min on the frontend; `assemble_nsd_bold.py` run on 3 presentations with
  7-volume windows gives first 3 volumes bit-identical to the main parcel files (the parcel
  reduction is a sparse product, column by column); every NSD window ends ≥ 5 volumes before the
  end of its run, so a 4-volume shift fits; dry run lists only the test's 4 jobs;
  `write_hemodynamic_shift_parcel_manifest` run (21,118 rows, all `n_vols` 7). The extraction
  itself has not been run (about a day on node5).

---

## 14:30 — Documentation check: dataset counts, generated tables, parameters and links

Kind: new feature, documentation

Solution S10 of the project's TODO list (approved 2026-12-15, model table generated).

- `workflow/documentation_checks/Snakefile` (new): rule `check_documentation`, outside the main
  workflow; inputs the `isc_inputs.tsv` of every dataset and one presentation manifest per dataset
  (`PRESENTATION_MANIFESTS`: Narratives `isc_manifest.tsv`, Nature Stories and NSD
  `parcel_extraction_manifest.tsv`, Caption Scene `csd_events_manifest.tsv`); output
  `results/tsv_summaries/dataset_counts.tsv`; numeric environment; the config is passed as
  `--config_json`, through `lambda wildcards: json.dumps(config)` (a plain string would have its
  braces read as wildcards). A rule without a conda environment fails on the frontend: Snakemake
  jobs there get `/opt/conda/miniconda3/bin` first on `PATH`, whose `python3` has no NumPy.
- `workflow/documentation_checks/scripts/check_documentation.py` (new): `dataset_counts()`
  (concepts, subjects, presentations, subjects per concept, presentations per subject and concept,
  shortest presentation per concept; Narratives lengths read from the parcel files with
  `mmap_mode`), `counts_table()` and `models_table()` (Markdown), `replace_block()` between
  `<!-- generated: <name> -->` and `<!-- end of generated table -->`, `parameter_problems()`
  (section 4 rows against `atlas`, `minimum_subjects_per_stimulus`, `nature_stories: subjects`,
  `regions`, `max_chunk_length`, `chunk_overlap`, `similarity_types`, `number_of_relabellings`,
  `random_seed`) and `broken_links()` (relative links of `README.md` and `docs/**/*.md`, anchors
  stripped). Exits with the list of problems.
- `docs/reference/study_overview.md`: section 2 split into a hand-written table (task, stimuli,
  TR) and the generated counts table (with *k* from the config); section 3 table generated, one
  row per model. The generated counts correct the NSD subjects per image: 4–8, not all 8.

Documentation: `docs/guides/running_and_troubleshooting.md` (new subsection "Checking the
documentation"), `docs/reference/workflow_implementation.md` (new section 12, sources now 13),
`docs/reference/study_overview.md`, `README.md` (index, layout), `docs/AI_USAGE.md`.

### Context

- Request: J. Salvalaggio approved S10 with the model table generated rather than checked, and
  asked to implement it.
- Files changed: the two new files and the documentation listed; `.claude/TODO/LLMmind_project.md`
  (P10 and S10 removed).
- Verified: `snakemake -s workflow/documentation_checks/Snakefile --use-conda --cores 1 --forceall`
  succeeds; 99 Markdown files, no broken link, every parameter row matches; the counts match the
  previous hand-written table except the NSD subjects per image; the model list of the config
  equals that of commit `2ad6172` (38 models).

---

## 15:10 — Shapes checks: time window, participants, task table and ISC profile

Kind: new feature, documentation

Solution S12 of the project's TODO list (code approved and implemented on 2026-12-15 in another
session, documented here). The `shapes_checks` test reproduces with the project's code the
one-off scripts that a collaborator put in `docs/` (`narratives_checks_p1_p2_p3.py`,
`narratives_isc_parcel_profile.py` and their output folders, left untouched) and extends them.

Code:

- `config/shapes_checks.yaml` (new): `shapes_introduction_seconds`, `shapes_silences_seconds`,
  `site`, `protocols` (label and `scanner_model`), `acquisition` (protocol and period per task),
  `release_tasks` (the three Milky Way versions → `milkyway`).
- `config/config.yaml`, `narratives:`: new keys `event_meta`, `participants_table`,
  `bold_sidecar_pattern`.
- `workflow/additional_tests/shapes_checks/Snakefile`: new rules `shapes_story_window_isc`,
  `shapes_scans`, `shapes_isc_profile` and `plot_shapes_isc_profile` (wildcard `{window}`:
  `whole_scan`, `story_window`); `shapes_scans` gets its settings as JSON through a function, so
  that the braces of `bold_sidecar_pattern` are not read as wildcards.
- New scripts: `story_window_isc.py` (ISC of each task cut to the story onset and duration of
  `event_meta.json`, with `compute_isc_from_files()`), `shapes_scans.py` (`check_protocols()`:
  `ManufacturersModelName`, `ReceiveCoilName`, `SequenceName`, `EchoTime`, `RepetitionTime` of
  every sidecar against the config, stopping before writing anything; `prior_viewing()` from the
  condition order of `participants.tsv`; the time-window, participants and task tables),
  `isc_profile.py` and `plot_isc_profile.py`.
- `public_datasets`: rule `copy_narratives_metadata`, run on 2026-12-15, copies the three kinds of
  release file into `narratives_dataset/` (documented in that project).

Results: story window from volume 33 in both Shapes tasks; their mean ISC 0.168 → 0.137 and
0.201 → 0.175 on the story window, the other tasks by at most 0.020; visual-network mean *z*
3.92 → 2.09 and 4.58 → 2.95 (22 and 23 → 14 and 17 of 29 parcels above 2 SD); correlation with
the mean of the other 16: 0.600 → 0.661 and 0.672 → 0.732; 32 of 59 and 29 of 58 subjects watched
the animation first; the sidecars confirm the three protocols (Shapes alone on `epfSM2d1_96`,
echo time 39 ms).

Documentation: `docs/reference/statistics.md` (section 8, new block "What else sets the Shapes
tasks apart", new "Taken together"), `docs/guides/additional_tests.md` (section 7),
`docs/reference/workflow_implementation.md` (section 8.3), `docs/reference/study_overview.md`
(section 7), `README.md` (Narratives input files, files that need an extra step, config keys),
`docs/AI_USAGE.md`.

### Context

- Request: J. Salvalaggio asked for the four Shapes checks that existed only as a collaborator's
  untracked scripts to be added to the workflow (S12), then to document them ("go on with both S12
  and S13").
- Files changed: the code listed (other session), the documentation listed (this session);
  `.claude/TODO/LLMmind_project.md` (P12 and S12 removed).
- Verified (other session): points 2 and 5 equal to the collaborator's outputs in every value;
  point 1 equal in 229 of 270 cells, the rest being the two columns they left empty, the
  `milkywaysynonyms` TR and the Shapes story length. Every number of the documentation was
  checked against the tables of `results/tests/shapes_checks/` on 2026-12-15.

---

## 15:15 — Duration controls use the 1.52 s TR of `milkywaysynonyms`

Kind: bugfix, documentation

Solution S13 of the project's TODO list (code approved and implemented on 2026-12-15 in another
session, documented here). The 17 `milkywaysynonyms` scans of Narratives have `RepetitionTime`
1.52 in their BOLD sidecars; the duration controls converted every Narratives scan with 1.5 s.

Code:

- `config/duration_length_controls.yaml`: new `repetition_time_exceptions: {milkywaysynonyms:
  1.52}`.
- `workflow/additional_tests/duration_length_controls/scripts/duration_length_controls.py`: new
  argument `--repetition_time_exceptions` (`unit=seconds`), used by `stimulus_table()`.
- `workflow/additional_tests/additional_tests.smk`: new `repetition_time_exceptions()`, passed by
  the rules `duration_length_controls` and `shapes_duration_length_controls`; `shapes_scans`
  checks every task's sidecar TR against the config.

Effect, old → new: `milkywaysynonyms` 7.43 → 7.52 min. All 18 tasks: ρ controlling for duration
0.424 / 0.468 / 0.549 → 0.423 / 0.467 / 0.549, still 24 / 24 / 24 models with q < 0.05;
brain-duration p ≥ 0.79 → ≥ 0.80; mean ISC with duration ρ = 0.18, p = 0.48 → ρ = 0.17,
p = 0.50. Without the Shapes tasks: 0.029 / 0.038 / 0.167 → 0.028 / 0.037 / 0.166; brain-duration
ρ −0.097 / −0.165 / −0.123 → −0.100 / −0.168 / −0.128, p ≥ 0.73 → ≥ 0.74; mean ISC with duration
ρ = 0.28, p = 0.30 → ρ = 0.27, p = 0.32; models with uncorrected model-duration p < 0.05: 4 → 2,
none after correction. Nature Stories unchanged. The main pipeline does not use the TR.

Documentation: `docs/reference/statistics.md` (section 8, "Duration and length"),
`docs/reference/fmri_preprocessing.md` and `docs/reference/study_overview.md` (TR rows),
`docs/guides/additional_tests.md` (section 3), `docs/reference/workflow_implementation.md`,
`docs/AI_USAGE.md`.

### Context

- Request: J. Salvalaggio approved S13 with the recommended option (an exception in the config,
  not reading the sidecars), then asked for its documentation.
- Files changed: the code listed (other session), the documentation listed (this session);
  `.claude/TODO/LLMmind_project.md` (P13 and S13 removed).
- Verified: both duration-control runs were repeated (other session); the numbers above were
  recomputed from `results/tests/duration_length_controls/` and
  `results/tests/shapes_checks/duration_length_controls/` on 2026-12-15. Not changed here: the
  manuscript (`supplementary.tex`, line 411 of the paper worktree) still quotes 0.424 / 0.468 /
  0.549.

---

## 15:45 — Story window: the release's 6-volume trim and two Milky Way subjects documented

Kind: documentation

- `docs/reference/statistics.md`, section 8, "What else sets the Shapes tasks apart", time-window
  bullet: the release's `code/run_isc.py` crops each scan to `[onset : onset + duration]` of
  `event_meta.json` and then drops `initial_trim = 6` volumes; `story_window_isc.py` does not drop
  them, so its ISC is close to the published one but not identical. `event_meta.json` holds one
  onset per task, from the first subject's `events.tsv`: TR 14 (21 s) for `milkyway`; in the
  retained scans, 17 of 18 `milkywayoriginal` and 17 of 18 `milkywayvodka` subjects start the story
  at 21 s, one of each at 13.5 s and 15 s, so their window starts 5 and 4 volumes after their
  story onset. Documented, not changed (the release does the same).
- `docs/reference/workflow_implementation.md`, section 8.3: `story_window_isc.py` uses
  `average_repeats_by_subject()` and `compute_leave_one_out_isc()`, not `compute_isc_from_files()`.

### Context

- Request: check the two open claims of the collaborator's summary to the group against the
  release, then document the Milky Way finding (TODO S14, approved as documentation only).
- Files: the two reference pages above, this changelog and its user version.
- Verified: `code/run_isc.py` and `code/compile_metadata.py` of the release read; the events files
  of every retained scan of the 18 tasks tabulated (one layout per task except `milkywayoriginal`
  and `milkywayvodka`, two each).
