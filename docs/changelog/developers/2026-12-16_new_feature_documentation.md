# 2026-12-16 — developer changelog

> *Written with AI assistance (Claude Code). See [`docs/AI_USAGE.md`](../../AI_USAGE.md).*

- Dataset download sub-project `workflow/dataset_download/` (new feature, documentation)
- Documentation review fixes: README layout, config keys moved to the downloading guide, `AI_USAGE.md` rows (documentation)
- Lab dataset links repointed to cold storage; NSD results of the hemodynamic shift test recorded (documentation)
- Hemodynamic shift test extended to Caption Scene (new feature, documentation)
- Enrichment in the summary tables; regional summary table (new feature, documentation)
- Figures drawn at their printed size, saved as PDF too (bugfix, new feature, removal, documentation)

---

## 12:30 — Dataset download sub-project `workflow/dataset_download/`

Kind: new feature, documentation

The downloads of the separate project `LLMmind/public_datasets/` now exist inside the project,
as a sub-project run on its own like the additional tests. `workflow/Snakefile` does not include
it, so the main pipeline is unchanged and does not rerun.

New files:

- `workflow/dataset_download/Snakefile`: the rules of `public_datasets/workflow/Snakefile`,
  with the same tools and the same targets (`all_narratives`, `all_caption_scene`,
  `all_nature_stories`, `all_nsd_data`; the default target is `all_dataset_download`).
  `configfile:` `config/config.yaml` and `config/dataset_download.yaml`.
- `workflow/dataset_download/envs/dataset_download_environment.yaml`: one pinned environment
  (7zip 26.06, awscli 2.43.4, datalad 1.8.0, git-annex 10.20260717, pandas 3.1.2, python 3.14.11,
  unzip 6.0, wget 1.25.0) instead of eight per-rule files, three pairs of which were identical.
  An unpinned solve picked datalad 0.9.3 with Python 3.15, hence the pins.
- `workflow/dataset_download/scripts/make_narratives_manifest.py`: from `public_datasets`; it
  takes the subject count, tasks, run tags, spaces, resolutions and descriptors as
  `snakemake.params` instead of reading its own YAML file (`yaml` import and
  `subject_list_from_config()` removed; subjects are `001` to `config["narratives"]["subjects"]`).
- `workflow/dataset_download/scripts/download_caption_scene_dataset.sh`: from
  `public_datasets/workflow/bash_scripts/`, unchanged apart from the attribution header.
- `config/dataset_download.yaml`: `narratives_release_tasks: [milkyway, schema]`, the release
  task labels that the main config does not list because their scans are renamed after their
  story; the manifest uses `config["narratives"]["tasks"] + config["narratives_release_tasks"]`,
  the same 30 names as the old `public_datasets/config/config.yaml`.
- `config/caption_scene_dataset_links.txt`: the 29,350 Caption Scene URLs (file IDs and paths
  only), now tracked; copied with `cp -p`, which keeps its modification time (2026-05-12).

Changes from the `public_datasets` rules:

- Paths: `results_molilab_cold_back/` → `resources/datasets/`; the DataLad clone in
  `resources/datasets/narratives_clone/` (was `narratives_dataset/cloned_dataset/`), the selected
  Narratives files directly in `resources/datasets/narratives_dataset/` (was
  `narratives_dataset/dataset/`). The outputs of `copy_narratives_scan_exclude` and
  `copy_narratives_metadata` are the main config's `scans_to_be_excluded`, `event_meta` and
  `participants_table`.
- `copy_narratives_scan_exclude` takes the clone marker as `ancient()`: in the lab
  `scan_exclude.json` (2026-05-21) is older than `.clone_complete` (2026-05-22), so the rule would
  have rewritten it and rerun the pipeline's Narratives analyses. It stays a separate rule from
  `copy_narratives_metadata` (not merged, as first proposed), so that a missing metadata file never
  rewrites it.
- `all_narratives` added to the `ruleorder`, since its marker also matches the output pattern of
  `fetch_from_narratives_manifest`.
- `fetch_from_narratives_manifest`: the "skip if the file exists" branch removed; it never ran,
  because Snakemake deletes a job's outputs before running it.
- Named inputs and outputs, `touch()` outputs instead of `touch` in `shell:`, spacing and
  indentation of `CLAUDE.md` section 4. The Nature Stories zip and `CSD.rar` are kept after
  extraction, as before.

Lab setup: one new link, `resources/datasets/narratives_clone ->
/mnt/molilab_cold_bak/LLMmind/downloaded_datasets/narratives_dataset/cloned_dataset`. No data were
moved. The four dataset links still go through `public_datasets/results_molilab_cold_back`; they
were not repointed because the hemodynamic shift test was reading NSD on node5.

Documentation: new `docs/guides/downloading_datasets.md` and `docs/reference/downloads.md`
(adapted from the guide and reference of `public_datasets`); `README.md` (documentation index,
repository layout, "Input data" with the licences of the four datasets, "Organising the input
data on disk", "Running the pipeline" with the download first and the one-line command);
`docs/reference/workflow_implementation.md` (new section 13, Sources now 14); `docs/AI_USAGE.md`.
The `public_datasets` changelogs stay in that project.

### Context

- Request: J. Salvalaggio asked for a sub-project that does what `public_datasets` does, inside
  `LLMmind_project`, following the rules of the other sub-projects, not included in the
  top-level Snakefile and run explicitly like the additional tests, with a README that explains
  how to run the download and then the pipeline (and both with one command). Approved on
  2026-12-16 without a configurable `download_dir` (links instead), with the rule that no
  archive is deleted after extraction (solution S9 of the project's TODO list).
- Files changed: listed above.
- Verified:
  - A dry run of the download Snakefile scheduled only `extract_caption_scene_csd`, whose marker
    had never been written. All 1,600 files of `CSD.rar` were already extracted. After the run,
    their sizes and modification times were unchanged, and the next dry run had nothing to do.
  - The manifest script, run outside Snakemake with the new params on the lab's clone, gave the
    same 837 rows (811 BOLD runs, 26 transcripts) as the old `narratives_files.tsv`, minus its
    811 outdated `events` rows. All 837 files exist.
  - A dry run of the main pipeline had nothing to do (about 25 min to build the DAG).

---

## 13:00 — Documentation review fixes

Kind: documentation

- `README.md`, "Repository layout": the `docs/guides/` line said only "How to run the pipeline
  and fix failed runs"; it now also names the dataset download and the additional tests, which
  have their own guides.
- `README.md`, "Input data": the subsection "Using data stored elsewhere" (the table of the
  `config/config.yaml` input keys per dataset, and the keys of the files the workflow writes) is
  removed. It was configuration detail, which `CLAUDE.md` section 1b keeps out of the README. Its
  content is now the subsection "Data downloaded elsewhere" at the end of section 2 of
  `docs/guides/downloading_datasets.md`, which also says that the download sub-project does not
  read these keys. "Organising the input data on disk" summarises it in one sentence and links to
  section 2 of the guide; the index line of the guide mentions it. No anchor pointed to the
  removed subsection.
- `docs/AI_USAGE.md`: `.gitignore` is marked `*` (it carries no header); the rows of
  `llmmind_paper_temp/CHANGELOG_jonas.md` and `llmmind_paper_temp/notes/INDICE-risolto.md` are
  removed, since that folder is a git-ignored worktree of the separate paper repository, and a
  sentence above the table says so.

### Context

- Request: J. Salvalaggio asked to check the documentation of `LLMmind_project`, then to run the
  documentation check, then to fix the three issues found: the stale `docs/guides/` line, the
  config-key table in the README, and the `AI_USAGE.md` rows.
- Files changed: `README.md`, `docs/guides/downloading_datasets.md`, `docs/AI_USAGE.md`, the two
  changelogs of 2026-12-16.
- Verified: before the fixes, `snakemake -s workflow/documentation_checks/Snakefile --use-conda
  --cores 1 --forceall` passed on 101 Markdown files and left `study_overview.md` and
  `results/tsv_summaries/dataset_counts.tsv` unchanged; it was run again after the fixes (links
  of all Markdown files). Every row of the `AI_USAGE.md` table was compared with the header of
  its file (role and date).

---

## 17:30 — Lab dataset links repointed; hemodynamic shift results recorded

Kind: documentation

- Lab setup (no code change): the links `resources/datasets/caption_scene_dataset`,
  `narratives_dataset`, `nature_stories_dataset` and `nsd_data_dataset` were repointed with
  `ln -sfn` from `/home/molinerislab/LLMmind/public_datasets/results_molilab_cold_back/...` to
  `/mnt/molilab_cold_bak/LLMmind/downloaded_datasets/...` (same targets, one link fewer), so
  nothing in the project reads through `LLMmind/public_datasets/` any more. That project's
  change of 2026-12-15 had already been committed there (935db65, 2026-12-16 11:05).
- `docs/guides/downloading_datasets.md`, section 2: the sentence saying that the four links go
  through `public_datasets` is replaced by "Every link points to cold storage directly".
- `docs/reference/fmri_preprocessing.md`, "Limitation: the hemodynamic delay": the NSD results of
  the hemodynamic shift test (run on node5, 2026-12-15 14:34 to 2026-12-16 12:03, 21.5 h): median
  alignment over the 14 vision models and 3 similarity types as a multiple of chance (*k*/999), per
  region, *k* and shift, computed from `results/tests/hemodynamic_shift/summary_hemodynamic_shift.tsv`;
  the "not run yet" sentence is removed.

### Context

- Request: J. Salvalaggio asked for the results of the hemodynamic shift run, then to retire
  `public_datasets` (TODO S9, approved on 2026-12-16).
- Files changed: `docs/guides/downloading_datasets.md`, `docs/reference/fmri_preprocessing.md`,
  `docs/AI_USAGE.md`, the two changelogs of 2026-12-16; the four links above.
- Verified: every link resolves; `snakemake -s workflow/dataset_download/Snakefile --use-conda
  --cores 1 -n` and `snakemake -s workflow/Snakefile --use-conda --cores 1 -n` both report
  "Nothing to be done"; no LLMmind Snakemake process was running on the frontend or node5. The
  shift-0 alignment passed the script's check against the published values (tolerance 10⁻⁶); the
  ratios to chance and the counts of models above shift 0 were computed from the summary table.

---

## 18:30 — Hemodynamic shift test extended to Caption Scene

Kind: new feature, documentation

- `config/hemodynamic_shift.yaml`: `shifts_volumes` is now a mapping per dataset,
  `nsd_data: [0, 1, 2, 3, 4]` (unchanged values) and `caption_scene: [0, 1, 2]`, with comments on
  why the datasets differ. Shift 3 for Caption Scene was considered and left out: the last window of
  708 of the 795 runs ends 2 volumes before the run's end (342 images would lose presentations).
- `workflow/additional_tests/hemodynamic_shift/Snakefile`:
  - new constants `CAPTION_SCENE_*`; `CAPTION_SCENE_EVENTS` reads the main
    `results/mind/caption_scene/manifests/csd_events_manifest.tsv` at parse time (text columns as
    `str`, to keep zero padding), and `CAPTION_SCENE_RUNS` gives each run key its BOLD file and
    subject; `PARCEL_MANIFESTS` and `PARCELS_DONE_FLAGS` map each dataset to its parcel manifest and
    flag; `wildcard_constraints` for `dataset` and `stimuli_type`;
  - new rule `write_caption_scene_hemodynamic_shift_manifests` (`run:`): adds the largest shift to
    `end_vol` and `n_vols`, adds `parcel_time_series` (named as `extract_caption_scene_parcels.py`
    names its outputs, below `results/tests/hemodynamic_shift/caption_scene/`) and `repetition`
    (cumulative count per image and subject, in manifest order); writes the whole manifest and one
    TSV per run in `manifest_by_run/`;
  - new rule `extract_caption_scene_hemodynamic_shift_run_parcels` (wildcard `run_key`, 795 jobs):
    the main workflow's `extract_caption_scene_parcels.py`, unchanged, in the Caption Scene
    environment, with the main workflow's `registration/sub-*_sampling_coordinates.npz`; and the
    gathering rule `extract_caption_scene_hemodynamic_shift_parcels`;
  - `hemodynamic_shift` now has wildcards `{dataset}` and `{stimuli_type}`: models
    `models_of(stimuli_type)`, model neighbours under `results/{stimuli_type}_models/{dataset}/`,
    region parcels `config["atlas"]["regions"][stimuli_type]`, region summary
    `all_model_brain_alignment_scores_{stimuli_type}.tsv`, *k* and shifts of the dataset. Outputs
    renamed `{dataset}_{stimuli_type}_model_level_hemodynamic_shift.tsv` and
    `..._summary_hemodynamic_shift.tsv`; `all_hemodynamic_shift` requests every stimulus type in
    each dataset's `stimuli_dir` (`nsd_data_vision`, `caption_scene_language`,
    `caption_scene_vision`);
  - the NSD rules are unchanged apart from `longest_shift = max(config["shifts_volumes"][DATASET])`,
    whose value (4) is unchanged, so the NSD extraction is not rerun (their `run:` code was left
    untouched, so the code trigger does not fire either).
- `scripts/hemodynamic_shift.py`: new arguments `--dataset` and `--stimuli_type`; the region ISC
  is keyed by the stimulus type instead of `"vision"`; `require_published()` filters the published
  table by `dataset` and `stimuli_type` instead of the hard-coded `nsd_data`.
- Removed: the old `results/tests/hemodynamic_shift/model_level_hemodynamic_shift.tsv` and
  `summary_hemodynamic_shift.tsv`, replaced by the `nsd_data_vision_` files.
- Documentation: `docs/guides/additional_tests.md` section 11 (both datasets, the table of shifts
  per dataset and why, the rules, outputs, the measured NSD extraction time of 21.3 h);
  `docs/reference/workflow_implementation.md` section 8; `docs/reference/fmri_preprocessing.md`
  ("Limitation: the hemodynamic delay"); `docs/reference/study_overview.md` (list of additional
  tests); `docs/AI_USAGE.md`.

### Context

- Request: J. Salvalaggio asked to extend the hemodynamic shift test to Caption Scene, mimicking
  NSD (shift 0 included), and to state in the documentation and the configuration file that the
  datasets use different shifts. The shifts were settled in the conversation: 1, 2 and 3 volumes
  were asked first; 3 was dropped after the check that it does not fit the runs.
- Files changed: listed above.
- Verified:
  - a dry run of the test schedules only the Caption Scene manifest, 795 run extractions, the
    gathering rule and the 3 alignment jobs, not the NSD manifest or extraction;
  - the Caption Scene manifest has 15,900 events, all with `n_vols` 8, and 795 run manifests;
    one run (`sub-01_ses-03_run-001`, 3 min on the frontend) was extracted, and the first 6 volumes
    of its 20 windows equal the main workflow's parcel files bit for bit;
  - the NSD alignment, recomputed under the new names (7 min on the frontend, shift-0 check
    passed), gave tables byte-identical to the old ones, which were then deleted;
  - a final dry run schedules only the 794 remaining Caption Scene run extractions, the gathering
    rule and the 2 Caption Scene alignment jobs.

---

## 18:15 — Enrichment in the summary tables; regional summary table

Kind: new feature, documentation

- `workflow/libraries/summarise_model_level.py`: new `model_level_table(path, table)`, moved from
  `summarise_alignment_scores.py` (pivot of an `all_*_alignment_scores*.tsv` table to one row per
  model or model pair); it now also adds `enrichment` (`observed_average_alignment_score` /
  `empirical_null_mean_alignment_score`) to the nearest-neighbour tables. The additional tests
  that import this module do not hash their code, so the move reruns nothing else.
- `workflow/alignment_summaries/scripts/summarise_alignment_scores.py`: uses the library
  function; `enrichment` added to the statistics of `model_brain` and `model_model`, so
  `summary_model_brain_alignment_scores*.tsv` and `summary_model_model_alignment_scores.tsv` gain
  `median_enrichment`, `minimum_enrichment`, `maximum_enrichment`. Existing columns unchanged.
- New `workflow/alignment_summaries/scripts/summarise_regional_alignment.py` and rule
  `summarise_regional_alignment` (`code` param, `llm_mind_alignment` environment), whose output
  `results/tsv_summaries/regional_alignment_summary.tsv` is appended to `ALIGNMENT_SUMMARIES` (so
  `rule all` builds it). Inputs: `all_model_brain_alignment_scores.tsv` and one
  `all_model_brain_alignment_scores_<region>.tsv` per `config["atlas"]["regions"]` key. One row
  per dataset, model class and region: `configurations`, `median_enrichment_whole_cortex`,
  `median_enrichment_region`, `tests_q05_whole_cortex`, `tests_q05_region` (BH within dataset,
  stimulus type, similarity and *k* on both sides) and `share_region_higher`.
- Docs: `docs/reference/workflow_implementation.md`, `docs/reference/statistics.md` (section 5),
  `docs/reference/brain_regions.md`, `docs/guides/running_and_troubleshooting.md` (section 2),
  `README.md` (outputs).

### Context

- Request: J. Salvalaggio asked that the values of the article computed by hand from the
  model-level tables (the regional summary table, median enrichments) be written by the main
  workflow, so that a rerun refreshes them.
- Files changed: listed above.
- Verified:
  - a dry run of the main workflow schedules only the 7 `summarise_alignment_scores` jobs (params
    changed) and `summarise_regional_alignment`; they ran on the frontend in 6 min;
  - the existing columns of the rewritten summary tables are identical to the previous tables;
  - `regional_alignment_summary.tsv` reproduces the article's regional table (1.18 to 1.38 and
    109 to 121 of 126 for Caption Scene vision models, 1.16 to 1.00 and 144 to 0 of 216 for its
    language models, 1.32 to 1.55 and 23 to 69 of 72 for Narratives, 1.41 to 1.11 and 3 to 0 for
    Nature Stories, 1.01 to 1.01 and 0 to 1 for NSD; shares 91.3%, 0.5%, 79.2%, 15.3%), and the
    new median enrichment gives the article's 1.059 and 1.092 (Caption Scene, Spearman, *k* = 125).

---

## 21:00 — Figures drawn at their printed size, saved as PDF too

Kind: bugfix, new feature, removal, documentation

The figures were drawn far larger than they are printed: `create_model_figure()` made them
`max(10, 0.75*number_of_models)` × 7 inches (28.5 × 7 inches for 38 models), the other scripts used
their own `figsize` (up to 17 × 6 inches), and the manuscript printed them about five times smaller,
so their 7-10 pt text printed at about 2 pt.

- `workflow/libraries/visualisation_utils.py`:
  - new constants `MM_PER_INCH`, `SINGLE_COLUMN_WIDTH` (90 mm), `ONE_AND_A_HALF_COLUMN_WIDTH`
    (140 mm), `FULL_WIDTH` (190 mm), the Elsevier artwork widths, and `FONT_SIZE` (7 pt),
    `LINE_WIDTH` (0.8 pt), `MARKER_SIZE` (3.5 pt);
  - `plt.rcParams.update()` on import sets every font size to `FONT_SIZE`, the line, axis, tick
    and cap sizes, and `pdf.fonttype = 42` (fonts embedded as text);
  - `create_model_figure()` takes no argument and returns a 190 × 85 mm figure
    (`MODEL_FIGURE_SIZE`) with constrained layout; `MODEL_FIGURE_HEIGHT`,
    `MODEL_FIGURE_MIN_WIDTH`, `MODEL_FIGURE_WIDTH_PER_MODEL` and `MODEL_FIGURE_MARGINS` removed;
  - `save_figure(fig, output_path)` loses `model_figure`, no longer calls `tight_layout()`,
    `subplots_adjust()` or `bbox_inches = "tight"` (which changed the saved size), and also writes
    the figure as PDF next to the PNG (`Path(output_path).with_suffix(".pdf")`);
  - `add_legend()` draws a figure legend below the axes (`loc = "outside lower center"`,
    `LEGEND_COLUMNS = 2`, no frame); `LEGEND_HEADROOM_FRACTION` and `legend_headroom_top()`
    removed, and `data_fitted_ylim()` and `set_alignment_score_y_axis()` no longer add the empty
    top quarter;
  - `y_axis_label()` puts `± <error>` on a second line; `ALIGNMENT_ENRICHMENT_LABEL` is now
    "Enrichment (observed / expected)" and `SPEARMAN_COEFFICIENT_LABEL` "Spearman's rank
    correlation", so the labels fit the printed height;
  - `MODEL_TICK_ROTATION = 90` (model names vertical, centred); `add_model_family_annotations()`
    alternates the family names between two rows above the axes (`ScaledTranslation`), and
    `TITLE_PAD` leaves room for both rows;
  - explicit font sizes removed and marker, line, cap, offset and pad sizes scaled to the printed
    size (significance rows `SIGNIFICANCE_ROW_OFFSET_POINTS = FONT_SIZE`, tick pad 19 pt).
- `workflow/libraries/compute_alignment_enrichment.py`: `enrichment_ylim()` no longer adds the
  legend headroom; the import of `legend_headroom_top` is removed.
- `workflow/visualisation/scripts/`: every `create_model_figure(len(...))` becomes
  `create_model_figure()`; `plot_spearman_alignment.py` `spearman_ylim()` drops the headroom;
  `plot_alignment_enrichment_model_size.py` draws at 190 × 110 mm with constrained layout and
  without explicit font sizes; the two heatmap scripts keep their content-based size (they are
  screen figures with one cell per pair) and use constrained layout.
- `workflow/additional_tests/shapes_checks/scripts/`:
  - `plot_isc_profile.py`: 190 × 150 mm and 190 × 90 mm, `save_figure()`;
  - `plot_shapes_similarity.py`: the line plot at 190 × 100 mm with its legend below the panels
    (`LEGEND_COLUMNS = 6`), `RANK_LABEL` on two lines; the heatmap grid keeps its size (25
    panels, a screen figure); both through `save_figure()`;
  - `plot_nearest_neighbour_enrichment.py`: the change labels are centred above the higher point
    of each model, with `CHANGE_LABEL_ROOM = 0.15` of the data range added on top.
- The visualisation rules have no `code_version` parameter, so they do not rerun by themselves:
  rerun them with `--forcerun` (command in the user changelog). The PDF files are written next
  to the declared PNG outputs and are not declared as outputs.

### Context

- Request: J. Salvalaggio approved S10 of the project TODO list (figures drawn at their printed
  size, one shared style) and asked to implement it.
- Files changed: listed above; `docs/reference/statistics.md` (section 7),
  `docs/guides/additional_tests.md`, `README.md` (outputs).
- Verified:
  - test plots drawn into a scratch folder from the real inputs: the Narratives and Caption Scene
    similarity-comparison Spearman plots (24 and 38 models) and the Caption Scene enrichment plot
    at *k* = 25; the 38 model names and the family names no longer overlap, and the PNG is
    2244 × 1003 pixels, 190 × 85 mm at 300 dpi;
  - the `shapes_checks` plot rules rerun with `--forcerun` (9 jobs) and every figure checked by
    eye;
  - a dry run of the main workflow with `--rerun-triggers mtime params input code` has nothing to
    do: only the plot scripts and the two plotting libraries changed, and only plotting scripts
    import them.
