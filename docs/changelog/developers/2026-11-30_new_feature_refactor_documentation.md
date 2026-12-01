# 2026-11-30 — developer changelog

> *Written with AI assistance (Claude Code). See [`docs/AI_USAGE.md`](../../AI_USAGE.md).*

- Regional crossover test: region vs whole cortex on Nature Stories and NSD; one bootstrap setting for every dataset (new_feature, refactor, documentation)
- Layer-depth test: the model-size analysis runs at every depth; one-off RSA size results replaced (new_feature, documentation)
- `run_additional_test.sh`: one script to run any additional test, all of them, or the model-size analysis (new_feature, documentation)
- Correction in `model_embeddings.md`: two family–similarity size trends keep their sign at every depth (documentation)
- `model_embeddings.md`: why the layer-depth test leaves out vision models (documentation)
- README: which `config/config.yaml` keys point to the input data, and which input paths are fixed in Snakefiles (documentation)
- Nature Stories onset correction moved into the workflow; three hard-coded input paths moved to the config (new_feature, refactor, documentation)

---

## 10:10 — Regional crossover test: region vs whole cortex on every single-modality dataset

Kind: new_feature, refactor, documentation

- `workflow/additional_tests/regional_crossover/scripts/regional_crossover_narratives.py` renamed
  to `regional_crossover_region_vs_whole_cortex.py` and generalised: `--language_region` →
  `--region`; new `--percentiles` (2 floats); bootstrap with `np.random.default_rng(seed)` and
  `rng.integers(0, n, n)` (as the Caption Scene script) instead of
  `np.random.RandomState(seed).choice(n, n)`; output rows `region`, `whole cortex`,
  `region - whole cortex`.
- `regional_crossover_caption_scene.py`: new `--percentiles` option replacing the hard-coded
  `[2.5, 97.5]`.
- `Snakefile`: `SINGLE_MODALITY` maps every dataset of `config["datasets"]` whose `stimuli_dir`
  has one key to that stimulus type (narratives, nature_stories: language; nsd_data: vision).
  Rule `regional_crossover_narratives` replaced by `regional_crossover_region_vs_whole_cortex`
  (wildcard `{dataset}`, constrained to `SINGLE_MODALITY`; inputs
  `results/{type}_mind/{dataset}/`, `results/mind/{dataset}/` and the `{type}` model neighbours).
  `BOOTSTRAP` dict (iterations, seed, percentiles) passed as `params` to both rules.
  `all_regional_crossover` expands `regional_crossover_{dataset}.tsv` over `SINGLE_MODALITY`.
- `config/regional_crossover.yaml`: per-dataset `bootstrap:` block replaced by
  `bootstrap_iterations: 2000`, `bootstrap_seed: 73`, `bootstrap_percentiles: [2.5, 97.5]`.
- Effect: Caption Scene cells and family table byte-identical; Caption Scene contrast intervals
  and the Narratives interval change (A − C [−0.0797, −0.0460] → [−0.0784, −0.0457];
  (A + D) − (B + C) [−0.0935, −0.0530] → [−0.0924, −0.0542]; Narratives [−0.3022, +0.2267] →
  [−0.3027, +0.2456]). New: Nature Stories language region 1.3131, whole cortex 1.5152, difference
  −0.2020 [−0.6061, +0.1010]; NSD visual region 1.0140, whole cortex 1.0019, difference +0.0121
  [−0.0010, +0.0245].
- Documentation: `docs/reference/regional_crossover.md` (sections 1–5, Changes),
  `docs/guides/additional_tests.md` (section 6, Changes), `README.md` (index line),
  `docs/AI_USAGE.md`.

### Context

- Request: the crossover test covered only Caption Scene and Narratives; the developer chose to
  add the region-vs-whole-cortex comparison on Nature Stories and NSD from the existing files (no
  main-pipeline change), with a single number of bootstrap iterations (2000 chosen: 50 instead of
  25 draws beyond each percentile) and a seed in the test's configuration file (73, the
  developer's choice). Approved on 2026-11-30, also with TODO S9 and S10 still unapproved.
- Files changed: `config/regional_crossover.yaml`, the `Snakefile` and both scripts of
  `workflow/additional_tests/regional_crossover/`, and the documentation above.
- Verification: dry run, then a run on the frontend
  (`snakemake -s workflow/additional_tests/regional_crossover/Snakefile --use-conda --cores 4
  --forcerun regional_crossover_caption_scene`, 5 jobs). The previous outputs were compared with
  `diff`: only the bootstrap bounds changed. The region and whole-cortex values of the three
  datasets equal the medians over models of `observed_average_number_of_common_neighbours` /
  `hypergeom_expected_common_neighbours` from `results/tsv_summaries/all_model_brain_alignment_scores{,_language,_vision}.tsv`
  (Spearman, largest *k*) to every printed decimal.

---

## 10:40 — Layer-depth test: model-size analysis at every depth

Kind: new_feature, documentation

- `workflow/additional_tests/layer_depth/Snakefile`: `MODEL_SIZE_TABLE`
  (`results/tsv_summaries/model_size_within_family_spearman.tsv`) added to `DEPTH_TARGETS`;
  `plot_alignment_enrichment_model_size` added to `ALLOWED_RULES`, so each inner run also writes
  the within-family ρ table and the line plots of its depth. New rule `layer_depth_model_size`
  (`run:` block, pandas) stacks the four depth tables and the main table's rows for
  `config["datasets"]` and `stimuli_type == "language"` into `MODEL_SIZE_BY_DEPTH`
  (`results/tests/layer_depth_model_size_within_family_spearman.tsv`) with a leading
  `relative_depth` column (0.25/0.5/0.67/0.75, 1 for the last layer); requested by `rule all`.
- Result: 150 rows (5 depths × 2 datasets × 3 similarity types × 5 families with ≥ 3 models,
  largest *k*). Positive ρ out of 15 per depth: Narratives 8/5/6/3/10, Nature Stories 7/3/5/8/4
  (25/50/67/75%/last layer); no consistent sign.
- Documentation: `docs/reference/model_embeddings.md` (section 3: the "model size" bullet now
  reports this table; the one-off RSA size trends with permutation p-values, the Gemma 3
  language-region decrease and the pooled 24-model trend are removed, as they were computed by
  scratchpad scripts and cannot be rerun), `docs/reference/statistics.md` (section 8, "Model
  size"), `docs/guides/additional_tests.md` (section 1: allowed rules, outputs, rerun recipe),
  `docs/AI_USAGE.md`.

### Context

- Request: "change the model size test to consider all available layer depths"; the developer
  chose to replace the one-off RSA results. Approved on 2026-11-30, also with TODO S9 and S10
  still unapproved.
- Files changed: `workflow/additional_tests/layer_depth/Snakefile` and the documentation above.
- Verification: inner dry runs with the default triggers would rerun 590 jobs per depth (code
  changes since the depth runs), with `--rerun-triggers mtime input` only the model-size job. Each
  depth's inner run was executed with `--rerun-triggers mtime input` (1 job each), then the outer
  Snakefile with the same triggers (dry run first: only `layer_depth_model_size` and `all`). The
  combined table has 15 rows per depth and dataset, *k* = 5 (Narratives) and 3 (Nature Stories).

---

## 11:10 — `run_additional_test.sh`

Kind: new_feature, documentation

- New `run_additional_test.sh` (project root; `#SBATCH` header as `run_snakemake_workflow.sh`,
  job name `LLMmind_test`). Usage: `<test|model_size|all> [--rerun] [snakemake arguments]`.
  Activates `workflow/envs/LLMmind_project`, then:
  - `<test>`: any folder of `workflow/additional_tests/` with a `Snakefile`; runs
    `snakemake -s workflow/additional_tests/<test>/Snakefile --use-conda --cores 4 --resources gpu=1`;
    `--rerun` adds `--forceall` (each test Snakefile defines only its own rules, so the main
    pipeline is never forced);
  - `all`: every test folder found by glob, `layer_depth` last;
  - `model_size`: the main target `results/tsv_summaries/model_size_within_family_spearman.tsv`,
    then the layer-depth test; with `--rerun` it adds
    `--forcerun plot_alignment_enrichment_model_size` and first deletes
    `results/tests/layer_depth_*/results/tsv_summaries/model_size_within_family_spearman.tsv`
    (refused together with `-n`/`--dry-run`).
  Default rerun triggers everywhere: the layer-depth test is not run with
  `--rerun-triggers mtime input` (developer's decision).
- Documentation: `docs/guides/additional_tests.md` (introduction, "Running the tests",
  "Rerunning", every section's commands; the inner-run recipe with
  `--rerun-triggers mtime input` removed; the wrong claim that `run_snakemake_workflow.sh` ends
  with the layer-depth test removed), `README.md` (test command, repository layout),
  `docs/AI_USAGE.md`.

### Context

- Request: the tests need multi-line commands, so one bash script for all of them, in the
  project root, without rerun-trigger overrides. Approved on 2026-11-30, also with TODO S9 and
  S10 still unapproved.
- Files changed: `run_additional_test.sh` (new) and the documentation above.
- Verification: `bash -n`; dry runs on the frontend: `all -n` (six tests, nothing to be done),
  `regional_crossover --rerun -n` (5 jobs: the test's own), `model_size --rerun -n` (refused, as
  intended), an unknown test name (refused), `model_size -n` (main pipeline and layer-depth
  test: nothing to be done).

---

## 12:00 — Size trends by depth: corrected statement

Kind: documentation

- `docs/reference/model_embeddings.md`, section 3, "Model size": "No family keeps the same sign
  across depths" replaced. Of the 30 family–similarity combinations, two have ρ < 0 at every
  depth and at the last layer: Gemma 2 / Spearman / Narratives and OpenLLaMA / Spearman / Nature
  Stories. Changes entry added.

### Context

- Request: the developer asked for the correction and the check that verifies it.
- Files changed: `docs/reference/model_embeddings.md`.
- Verification: pandas on `results/tests/layer_depth_model_size_within_family_spearman.tsv`,
  grouped by dataset, similarity and family (sign at all five depths), and positive/negative/zero
  counts per dataset and depth: Narratives 8/6/1, 5/10/0, 6/7/2, 3/12/0, 10/5/0; Nature Stories
  7/7/1, 3/11/1, 5/10/0, 8/5/2, 4/9/2 (25/50/67/75%/last layer). The positive counts match the
  documented table.

---

## 14:30 — Layer-depth test: why vision models are left out

Kind: documentation

- `docs/reference/model_embeddings.md`, section 3, "Which layer": new paragraph. Vision models
  are excluded by design (depths taken from decoder-LM brain-encoding studies; only the text
  datasets in `config/layer_depth.yaml`). Technically `embed_image()` passes
  `output_hidden_states` and `relative_depth`, but `final_norm()` only resolves `ln_f`/`norm` on
  the model or `language_model`: `Dinov2Model` uses `layernorm`, and the timm checkpoints
  (`TimmWrapperModel`) presumably hold it under `timm_model.norm`, so an intermediate depth would
  raise the "no final norm" `ValueError`. Changes entry added.

### Context

- Request: the developer asked why the layer-depth test does not consider vision models, then
  asked to add the explanation to the documentation.
- Files changed: `docs/reference/model_embeddings.md`.
- Verification: read `get_embeddings.py` (`final_norm`, `embed_image`, `load_model`),
  `config/layer_depth.yaml` and the vision models' `config.json` (`Dinov2Model`; timm
  `architecture` keys). Not run: the timm module path and hidden-state output are unverified,
  as the paragraph states.

---

## 16:10 — README: input paths for data stored elsewhere

Kind: documentation

- `README.md`, "Input data": new subsection "Using data stored elsewhere". It lists the input
  keys of `config/config.yaml` per dataset (`caption_scene`: `bold_glob`, `t1w_pattern`,
  `stimuli_dir.vision`; `narratives`: `bold_pattern`, `scans_to_be_excluded`; `nature_stories`:
  `responses_dir`, `mappers_dir`, `run_onsets`, `textgrids_dir`, plus `features_matrix` and
  `english1000` for `check_nature_stories_textgrids` only; `nsd_data`: `dataset_dir`,
  `stimuli_hdf5`), and the three input paths hard-coded in Snakefiles:
  `caption_scene_run_table_path()` (`V1/stimuli/CSD/`) and `CAPTION_SCENE_IMAGE_CAPTION_TSV` in
  the Caption Scene Snakefile, and the transcript directory in
  `rename_narratives_stimuli_transcipts`. It also states that the remaining dataset keys
  (`stimuli_dir.language`, NSD `stimuli_dir.vision`, `excluded_stimuli`, `stimuli_ready`) are
  written by the workflow under `resources/datasets/`.

### Context

- Request: the developer asked for the README to list the file paths to change so that the
  workflow runs on downloaded data stored elsewhere.
- Files changed: `README.md`.
- Verification: grepped `resources/datasets` in `config/config.yaml` and in every Snakefile and
  script under `workflow/` (not the conda environments); checked that the NSD Snakefile passes
  `nsd_data.dataset_dir` to its scripts. Not run: a workflow dry run with relocated data.

---

## 16:50 — Nature Stories onsets derived by the workflow; input paths in the config

Kind: new_feature, refactor, documentation

- New rule `derive_nature_stories_run_onsets` in
  `workflow/dataset_processing/nature_stories_dataset/Snakefile`, with the script
  `scripts/derive_nature_stories_run_onsets.py`, moved from the separate download workflow
  (`public_datasets`). Inputs: the archive's `responses/run_onsets.json` (new config key
  `nature_stories.archive_run_onsets`) and the 11 `S??_BOLD.hdf`; output: `nature_stories.run_onsets`
  (`responses/new_run_onsets.json`, path unchanged). The script now takes `--run_onsets` and
  `--bold_files` instead of `--responses_dir` plus a glob; the algorithm is unchanged. Conda env:
  `nature_stories_dataset_processing_environment.yaml` (has numpy and h5py).
- The Snakefile now reads the story names at parse time from the archive file
  (`NATURE_STORIES_ARCHIVE_RUN_ONSETS`), since the corrected file may not exist yet;
  `write_nature_stories_parcel_manifest(run_onsets, output_tsv)` reads the corrected onsets and
  `test_trs` from `input.run_onsets` at run time, and its rule's `data` param no longer lists
  `NATURE_STORIES_RUN_METADATA`.
- Three hard-coded input paths moved to `config/config.yaml`, same values:
  `caption_scene.run_tables_dir` (used by `caption_scene_run_table_path()`),
  `caption_scene.image_caption_table` (`CAPTION_SCENE_IMAGE_CAPTION_TSV`) and
  `narratives.transcripts_dir` (new param of `rename_narratives_stimuli_transcipts`).
- Rerun avoided: the edits changed the code/params of `write_nature_stories_parcel_manifest`
  and `rename_narratives_stimuli_transcipts`, which would have rerun the Nature Stories ISC and the
  Narratives embeddings and everything downstream (5034 jobs in the dry run) although their
  outputs do not change. `snakemake --cleanup-metadata` was run on their outputs
  (`results/mind/nature_stories/manifests/parcel_extraction_manifest.tsv`,
  `resources/datasets/narratives_dataset/.stimuli_ready`,
  `resources/datasets/narratives_dataset/stimuli/transcripts_renamed`). The existing
  `new_run_onsets.json` has no Snakemake record and is newer than its inputs, so the new rule does
  not run.
- Docs: README ("Run/story onset metadata" input, "Input files that are not plain downloads",
  "Using data stored elsewhere" table; the hard-coded-paths paragraph removed);
  `docs/reference/fmri_preprocessing.md`, new section "Corrected Nature Stories story boundaries"
  (moved from the README, method from the download workflow's documentation);
  `docs/reference/nature_stories_stimuli.md` link.

### Context

- Request: the developer approved moving the onset rule from `public_datasets` into this workflow
  and moving the hard-coded input paths to the config (TODO P9 partly).
- Files changed: `config/config.yaml`, the Caption Scene, Narratives and Nature Stories
  Snakefiles, the new script, `README.md`, `docs/reference/fmri_preprocessing.md`,
  `docs/reference/nature_stories_stimuli.md`, `docs/AI_USAGE.md`.
- Verification: the moved script, run on the 11 `S??_BOLD.hdf` files, gives the same boundaries
  in every subject and a JSON whose content equals the existing `new_run_onsets.json` (the layout
  differs: the existing file has one story per line). A dry run before the metadata cleanup
  scheduled 5034 jobs; after it, "Nothing to be done".
