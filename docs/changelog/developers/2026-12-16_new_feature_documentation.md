# 2026-12-16 — developer changelog

> *Written with AI assistance (Claude Code). See [`docs/AI_USAGE.md`](../../AI_USAGE.md).*

- Dataset download sub-project `workflow/dataset_download/` (new feature, documentation)
- Documentation review fixes: README layout, config keys moved to the downloading guide, `AI_USAGE.md` rows (documentation)
- Lab dataset links repointed to cold storage; NSD results of the hemodynamic shift test recorded (documentation)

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
