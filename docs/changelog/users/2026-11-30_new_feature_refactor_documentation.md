# 2026-11-30 — changes for users

> *Written with AI assistance (Claude Code). See [`docs/AI_USAGE.md`](../../AI_USAGE.md).*

- The regional crossover test now also covers Nature Stories and NSD, and uses one bootstrap setting (new_feature, refactor, documentation)
- The layer-depth test now runs the model-size analysis at every depth (new_feature, documentation)
- New `run_additional_test.sh` runs any additional test, all of them, or the model-size analysis (new_feature, documentation)
- Correction: two families keep a negative size trend at every layer depth (documentation)
- The documentation now explains why the layer-depth test covers language models only (documentation)
- The README now lists the settings to change when the data are stored elsewhere (documentation)
- The corrected Nature Stories story boundaries are now computed by the workflow; all input paths are in the configuration (new_feature, refactor, documentation)

---

## 10:10 — Regional crossover test on Nature Stories and NSD

Kind: new_feature, refactor, documentation

- Until now the test compared a brain region with the whole cortex on Narratives only. It now does
  the same on Nature Stories (language models, language region) and on NSD (vision models, visual
  region). New result files: `results/tests/regional_crossover/regional_crossover_nature_stories.tsv`
  and `regional_crossover_nsd_data.tsv`.
- Results: on neither dataset is the region clearly different from the whole cortex. Nature
  Stories has only 11 stories, so its uncertainty is large; on NSD the vision models are only just
  above chance in both.
- Every dataset now uses the same bootstrap: 2000 iterations and random seed 73, both set in
  `config/regional_crossover.yaml`. The alignment values do not change, but the bootstrap
  intervals of Caption Scene and Narratives shift slightly and no longer match the collaborator's
  original numbers exactly.
- Run it as before:
  `snakemake -s workflow/additional_tests/regional_crossover/Snakefile --use-conda --cores 1`.
  Details: `docs/reference/regional_crossover.md` and `docs/guides/additional_tests.md`, section 6.

---

## 10:40 — Model size at every layer depth

Kind: new_feature, documentation

- The layer-depth test now also checks, at each depth (25, 50, 67, 75%), whether larger models
  within a family align better with the whole cortex, using the same analysis as the main
  results. All depths and the last layer are gathered in one table:
  `results/tests/layer_depth_model_size_within_family_spearman.tsv`; each depth also has its own
  line plots.
- Result: no depth shows a consistent size trend on Narratives or Nature Stories.
- The earlier size-by-depth results in the documentation (on RSA, with p-values) came from
  one-off scripts that cannot be rerun and have been replaced by these.
- Details: `docs/reference/model_embeddings.md`, section 3, and `docs/guides/additional_tests.md`,
  section 1.

---

## 11:10 — One script to run the additional tests

Kind: new_feature, documentation

- `run_additional_test.sh`, in the project root, replaces the long Snakemake commands of the
  additional tests:
  - `bash run_additional_test.sh regional_crossover` runs one test (any folder of
    `workflow/additional_tests/`) where its results are missing or outdated;
  - add `--rerun` to recompute it anyway, or `-n` for a dry run;
  - `all` runs every test, the layer-depth test last; `model_size` reruns the model-size analysis
    at the last layer and at every depth;
  - `sbatch run_additional_test.sh layer_depth` runs on node5, needed for the GPU test.
- A rerun of the layer-depth test now recomputes everything Snakemake sees as outdated, which
  currently means every embedding of every depth (about 5 h 30 min on the GPU).
- Details: `docs/guides/additional_tests.md`.

---

## 12:00 — Size trends by depth: corrected statement

Kind: documentation

- The layer-depth documentation said that no model family keeps the same direction of size trend
  across depths. Two do, both negative: Gemma 2 under Spearman similarity on Narratives and
  OpenLLaMA under Spearman similarity on Nature Stories (three models each). The overall
  conclusion, no consistent size trend, is unchanged.

---

## 14:30 — Why the layer-depth test covers language models only

Kind: documentation

- The layer-depth test reads only language models. This was a design choice: the depths tested
  come from brain studies of language models, and the test uses only the text datasets. Running
  vision models at other depths would also need a small code change first.
- Details: `docs/reference/model_embeddings.md`, section 3, "Which layer".

---

## 16:10 — Where to set the paths of the downloaded data

Kind: documentation

- If your copy of the datasets is not under `resources/datasets/`, the README section "Using
  data stored elsewhere" lists the settings in `config/config.yaml` that point to it.
- Three files (the Caption Scene run tables and caption translations, and the Narratives
  transcripts) must still be at their default paths, or linked there.

---

## 16:50 — Corrected Nature Stories boundaries computed by the workflow

Kind: new_feature, refactor, documentation

- You no longer need to supply `responses/new_run_onsets.json` for Nature Stories: the workflow
  computes it from the downloaded files (the archive's `responses/run_onsets.json` and the
  `S??_BOLD.hdf` responses). The existing file is kept, so nothing is recomputed.
- Every input path is now set in `config/config.yaml`; the README section "Using data stored
  elsewhere" lists the keys. The Caption Scene run tables and caption translations and the
  Narratives transcripts no longer have to sit at fixed paths.
- How the boundaries are corrected: `docs/reference/fmri_preprocessing.md`, section "Corrected
  Nature Stories story boundaries".
