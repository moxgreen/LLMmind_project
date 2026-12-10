# 2026-12-10 — developer changelog

> *Written with AI assistance (Claude Code). See [`docs/AI_USAGE.md`](../../AI_USAGE.md).*

- New reference page: workflow implementation and script inventory (documentation)
- Narratives dependency test: nearest-neighbour alignment without the Shapes units (new_feature, documentation)
- Similarity-type test reads the alignment summary path from the shared constant (refactor)
- Workflow implementation page: every description checked against the code (documentation)
- Local run scripts no longer mentioned in the documentation (documentation)
- Documentation checked against the code and the results: five corrections (documentation)

---

## 12:00 — New reference page: workflow implementation and script inventory

Kind: documentation

- New `docs/reference/workflow_implementation.md`: per sub-project, the `Snakefile` path, what the
  sub-project does, and a description of every script and rule (dataset processing, brain- and
  model-space nearest neighbours, brain-model and model-model alignment, Spearman RSA, the
  additional tests and their runner, the summary-table conventions, visualisation and every
  module of `workflow/libraries/`). Method details that already had a home
  (`fmri_preprocessing.md`, `nature_stories_stimuli.md`, `model_embeddings.md`, `statistics.md`,
  `brain_regions.md`, `regional_crossover.md`, `study_overview.md`) are linked, not copied.
- Additions over the manuscript appendix it comes from: `workflow/libraries/relabelled_rsa.py`
  (the RSA helpers of the additional tests, with the 1e-5 check against the published
  coefficients); a note that the comparison of the corrected Nature
  Stories story lengths with ds003020 was a one-off check, not a rule.
- `README.md`: index line for the new page. `docs/reference/study_overview.md`, section 5: row
  pointing to it, and an entry in its `## Changes`.
- No code or configuration changed.

### Context

- Request: the developer decided to remove Appendix A ("Workflow Implementation and Script
  Inventory") from the manuscript and to keep its content in the project documentation, at the
  same level of detail. No existing page held a script inventory, so a new one was created.
- Files changed: `docs/reference/workflow_implementation.md` (new), `README.md`,
  `docs/reference/study_overview.md`, `docs/AI_USAGE.md` (new rows and dates), this changelog and
  the user changelog of the day.
- Verified: every Python script, `Snakefile` and library module tracked under `workflow/` at
  commit `20d9d89` appears on the page (checked with `git ls-files`); every page it links to
  exists and holds the linked topic. The script descriptions were taken from the appendix, which
  was written from the code, and were not rechecked one by one against the code.

---

## 15:15 — Narratives dependency test: nearest-neighbour alignment without the Shapes units

Kind: new_feature, documentation

- `workflow/additional_tests/narratives_dependencies/scripts/narratives_dependencies.py`: new
  functions `nearest_neighbour_tests(excluded, args)` (brain top-*k* recomputed on the kept rows of
  the ISC matrix with `compute_blockwise_topk_from_embeddings`, model top-*k* with
  `compute_topk_on_concept_subset` (cap on the whole file), observed sum of common neighbours with
  `compute_common_neighbours`, null sums with `compute_relabelled_common_neighbours_for_all_k`
  (model side relabelled, same seed and stream as the pipeline), p-value from integer sums with
  `empirical_upper_tail_p_value`, BH per similarity type), `require_published_p_values` (the
  all-unit p-values must match `model_level_significance` on the published table within
  `PUBLISHED_TOLERANCE` = 1e-5) and `leave_out_nearest_neighbours` (checks `none` and the block
  named by the new constant `SHAPES_BLOCK = "shapes"`, aggregated per check and similarity type).
  New arguments `--alignment_summary`, `--number_of_neighbours`, `--leave_out_nearest_neighbours`.
- `workflow/additional_tests/narratives_dependencies/Snakefile`: new input `alignment_summary`, new
  param `number_of_neighbours` (`config["narratives"]["number_of_neighbours"]`, 5), new output
  `results/tests/narratives_dependencies/leave_out_nearest_neighbours.tsv`.
- `workflow/additional_tests/additional_tests.smk`: new constant `ALIGNMENT_SUMMARY`.
- Result (cosine / Pearson / Spearman, 24 language models): all 18 units, median alignment
  0.350 / 0.378 / 0.461, q < 0.05 for 0 / 0 / 23; without both Shapes units (16 units, null mean
  ≈ 0.334 instead of ≈ 0.294), median alignment 0.363 / 0.388 / 0.456, p < 0.05 for 0 / 0 / 17,
  q < 0.05 for 0 / 0 / 14.
- Documentation: `docs/reference/statistics.md` section 8 (new paragraph and table, opening
  paragraph, sentence "not repeated without Shapes" removed), `docs/guides/additional_tests.md`
  section 2 (what it does, settings, outputs, run time), `docs/reference/workflow_implementation.md`
  (`narratives_dependencies` entry).
- `run_additional_test.sh` needs no change: it runs a test by its folder name.

### Context

- Request: after the history of the Narratives result was written up for the supervisor, the
  developer asked whether the nearest-neighbour alignment could be computed without the two Shapes
  tasks, and approved adding it to the Narratives dependency test (option A, step 1 of IS23,
  nearest-neighbour part only).
- Files changed: the three workflow files above, the three documentation pages above,
  `docs/AI_USAGE.md`, and both changelogs of the day (renamed from `2026-12-10_documentation.md`, then again at 15:19).
- Verification: the test ran on the frontend in 9 min 44 s
  (`snakemake -s workflow/additional_tests/narratives_dependencies/Snakefile --use-conda --cores 1`);
  the all-unit run reproduced the published model-level p-values (the script stops otherwise), and
  the medians and counts match the "Published ISC" row of the similarity-type test (4 / 9 / 23 with
  p < 0.05, 0 / 0 / 23 with q < 0.05); `restricted_permutations.tsv`, `leave_out.tsv` and
  `unit_distinctness.tsv` are byte-identical to the outputs of 2026-11-30.

---

## 15:19 — Similarity-type test reads the alignment summary path from the shared constant

Kind: refactor

- `workflow/additional_tests/similarity_type_check/Snakefile`: the input `alignment_summary` is
  now `ALIGNMENT_SUMMARY` from `workflow/additional_tests/additional_tests.smk` (added at 15:15)
  instead of the literal `"results/tsv_summaries/all_model_brain_alignment_scores.tsv"`, so the
  path is defined once for the additional tests. Same file, no behaviour change.
- Not changed: `workflow/additional_tests/layer_depth/Snakefile` still lists this path and the
  Spearman summary path literally in `DEPTH_TARGETS`.

### Context

- Request: the developer approved replacing the duplicated path after the 15:15 change.
- Files changed: the Snakefile above, `docs/AI_USAGE.md`, both changelogs of the day (renamed to
  `2026-12-10_new_feature_refactor_documentation.md`).
- Verification: `snakemake -s workflow/additional_tests/similarity_type_check/Snakefile
  --use-conda --cores 1 -n` reports nothing to be done, so the input is unchanged.

---

## 16:00 — Workflow implementation page: every description checked against the code

Kind: documentation

- `docs/reference/workflow_implementation.md`: every script, rule and library description compared
  with the code of `20d9d89` (code identical to `2ad6172`; `git diff 2ad6172 HEAD -- workflow
  config` is empty).
- Wrong descriptions corrected (they came from the manuscript's Appendix A, which had the same
  errors): `create_isc_manifest.py` builds the list from the eligible stimuli (stimulus files minus
  the exclusion file, as `get_embeddings.load_stimuli()` selects them) and requires an ISC file
  for each, instead of discovering ISC files; `create_isc_dataframe.py` writes one `isc` column
  holding each 200-value vector, not one column per parcel; `spearman_scores.py` only reads and
  validates the RSA TSVs for the plots (`read_spearman_scores()`); `parquet_io.py` has only
  `read_parquet()`; `assemble_nsd_bold.py` calls `nsdcode.interp_wrapper.interp_wrapper` with the
  cached func1pt8-to-MNI transform, as `NSDmapdata.fit()` does, not `NSDmapdata`;
  `fetch_mni_template` downloads with `curl` from the TemplateFlow S3 URL; the QC plot is drawn by
  `register_caption_scene_t1w` (`antsRegistrationSyNQuick.sh -t s`).
- Descriptions completed from the code: window and retention logic of
  `make_caption_scene_manifest.py` and `make_nsd_manifest.py`; `inside_threshold` and the
  empty-parcel stop of `compute_caption_scene_sampling_coordinates.py`; configurable spline order
  of `extract_caption_scene_parcels.py`; TemplateFlow download in `extract_narratives_parcels.py`;
  `MAX_SHIFT = 3` and `TOLERANCE = 1e-10` of `derive_nature_stories_run_onsets.py`; mapper
  renormalisation and voxel QC table of `extract_nature_stories_parcels.py`; the expected-subject
  check of `compute_nature_stories_isc.py`; clipping in `compute_llm_nearest_neighbours.py`;
  `bitsandbytes` loading in `get_embeddings.py`; which side is fixed and relabelled in both relabel
  scripts; pair-order check in `aggregate_all_llm_llm_p_value_outputs.py`; null at both levels in
  the RSA script and long format of its aggregate; the checks against the published tables in
  the additional tests; heatmap contents; the helpers of `compute_alignment.py`,
  `compute_nearest_neighbours.py`, `compute_statistics.py` and `visualisation_utils.py`.

### Context

- Request: the developer asked to check the script descriptions against the code one by one.
- Files changed: `docs/reference/workflow_implementation.md` (body, Sources, `## Changes`),
  `docs/AI_USAGE.md`, this changelog and the user changelog of the day.
- Verified: the 67 tracked Python files and the Snakefile rules named on the page were checked
  one by one. Where a description makes a specific claim (dataset processing, nearest neighbours,
  relabelling, RSA, the libraries those use), the code was read in full; the plotting scripts,
  `visualisation_utils.py` and the additional-test scripts were checked through their functions,
  comments and outputs.

---

## 16:30 — Local run scripts no longer mentioned in the documentation

Kind: documentation

- The two local batch scripts of the lab's server, listed in `.gitignore` and never part of the
  repository, are no longer named anywhere in the documentation:
  - `README.md`: the two lines of the repository layout removed; the additional-tests command is
    now `snakemake -s workflow/additional_tests/<test>/Snakefile --use-conda --cores <N>`.
  - `docs/guides/additional_tests.md`: every command rewritten as a Snakemake command on the test's
    Snakefile, `--forceall` for a forced rerun, `--resources gpu=1` for the layer-depth test; the
    model-size analysis as two commands, with the per-depth tables to delete before a forced
    rerun; `## Changes` entry of 2026-11-30 11:10 reworded, new entry added.
  - `docs/guides/running_and_troubleshooting.md`: three `## Changes` entries reworded.
  - `docs/reference/workflow_implementation.md`: section 8.4 removed.
  - Past changelogs reworded without the names: developers 2026-11-19, 2026-11-23, 2026-11-25 and
    2026-11-30 (its 11:10 section now records the documentation change only), users 2026-11-23,
    2026-11-25 and 2026-11-30.
  - `docs/AI_USAGE.md`: the two scripts' rows removed.
- `.gitignore` still lists both scripts, so that they stay untracked.

### Context

- Request: the developer said these are local files for running the workflow and the tests on the
  lab's server, and should not be mentioned anywhere in the project or the manuscript.
- Files changed: those listed above, this changelog and the user changelog of the day.
- Verified: `grep -rn` over the project (outside `.gitignore`) finds no mention left.

---

## 17:00 — Documentation checked against the code and the results: five corrections

Kind: `documentation`

Every page of the README, `docs/guides/` and `docs/reference/` was checked against the code,
`config/*.yaml`, `results/tsv_summaries/` and `results/tests/`. Five errors were fixed:

- `README.md`, "Outputs": the three summary tables were said to carry
  `model_level_empirical_p_value`; `all_spearman_alignment_scores*.tsv` has
  `empirical_upper_tail_p_value` instead. Both columns are now named.
- `README.md`, "Repository layout": the `docs/reference/` line listed four topics; it now lists
  all nine pages.
- `docs/reference/study_overview.md`, sections 2 and 3: commit `da29acf` replaced by `2ad6172`,
  the version named in the run guide. Between the two, `git diff` shows only input paths moved to
  the config, the onset derivation moved into a rule (same boundaries, per the 2026-11-30 developer
  changelog), renamed plots and comments, so the manifests and the model list are unchanged.
- `docs/reference/study_overview.md`, section 6, "Not reproduced by the repository": the Nature
  Stories item described the corrected run onsets as a one-off check and pointed to a README
  section that no longer covers them; since `2ad6172` they come from rule
  `derive_nature_stories_run_onsets`. The item now names the comparison with the `ds003020`
  lengths, the part that is still one-off. Added the BOS-token check
  (`model_embeddings.md`, section 3), run once on 2026-11-26.
- `docs/guides/running_and_troubleshooting.md`, `## Changes`: the 2026-11-26 16:40 and 17:30
  entries swapped into date order.

### Context

- Request: the developer asked for a check of all local documentation against the code and the
  results, then for the errors found to be fixed (without mentioning a release tag).
- Files changed: `README.md`, `docs/reference/study_overview.md`,
  `docs/guides/running_and_troubleshooting.md`, this changelog and the user changelog of the day
  (`docs/AI_USAGE.md` already carried today's date for all of them).
- Verified: the summary-table columns and statistics read with pandas; model counts (38, 24
  language, 14 vision) and Narratives counts (18 tasks, 324 subjects, 681 scans) recomputed from
  the config and `isc_manifest.tsv`; the Narratives language-region significance (24/24/21)
  recomputed with Benjamini-Hochberg; `git diff da29acf 2ad6172` read for the dataset processing,
  libraries and top-level Snakefile; every backticked path and identifier in the doc bodies
  checked for existence.
