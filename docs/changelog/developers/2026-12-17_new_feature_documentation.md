# 2026-12-17 — developer changelog

> *Written with AI assistance (Claude Code). See [`docs/AI_USAGE.md`](../../AI_USAGE.md).*

- Untrained-models test: five seeds, visual and language regions, stimulus controls (new feature, documentation)

---

## 10:30 — Untrained-models test: five seeds, visual and language regions, stimulus controls

Kind: new feature, documentation

The additional test `untrained_models` now runs the three follow-up checks of the authors' note on
the untrained-model control: repeated random seeds, the two brain regions, and simple stimulus
properties tested like a model. No result of the main pipeline changes.

- `config/untrained_models.yaml`: `random_initialisation_seeds: [0, 1, 2, 3, 4]` (was `[0]`); new
  keys `stimulus_controls` (control name → stimulus type: `english_caption_characters`,
  `chinese_caption_characters`, `image_pixels`, `image_mean_luminance`, `image_colour_histogram`),
  `control_pixel_side: 16`, `control_histogram_bins: 8`.
- New `workflow/additional_tests/untrained_models/scripts/stimulus_features.py`, run by the new rule
  `stimulus_controls` in the embedding environment (it needs Pillow): one parquet per control in
  `results/tests/untrained_models/stimulus_controls/<control>_features.parquet`, index `stimulus`
  and integer dimension columns, like the embedding files. English length = characters of the
  stripped `stimuli/transcripts/<concept>.txt`; Chinese length = characters of `chinese_caption`
  in `image_caption_table`; pixels = `Image.resize((16, 16), BOX)` of the RGB image, flattened
  (768); luminance = mean of `convert("L")`; histogram = joint RGB histogram with 8 bins per
  channel, as fractions (512).
- `scripts/untrained_models.py`:
  - new arguments `--regions`, `--alignment_summaries` (one per region), `--controls`,
    `--control_stimuli_types`, `--control_features`; `--brain_neighbours` now takes one file per
    region and similarity type; `--alignment_summary` removed.
  - `model_neighbours()`: model embeddings through `compute_topk_on_concept_subset()` as before;
    controls without the cap, vectors through `compute_blockwise_topk_from_embeddings()`,
    single-number features through the new `scalar_neighbours()` (absolute difference, ties broken
    by `np.lexsort` on a uniform draw from `random_seed`; a constant row would otherwise be
    rejected, and the cap would clip every value at the mean).
  - `alignment_tests()` now takes the model neighbours instead of an embedding path.
  - `published_significance()` takes the row and the summary path; the published check now also
    covers each trained model in the region of its own stimulus type
    (`all_model_brain_alignment_scores_{vision,language}.tsv`). Published q is kept only for
    trained models in the whole cortex; every other q is BH by region, similarity type, *k*,
    weights and seed (`groupby(..., dropna = False)`).
  - output table: new column `region` (`whole_cortex`, `vision`, `language`), `weights` also
    `control`; sorted stably by region, similarity type and *k*.
- `Snakefile`: `BRAIN_DIRS` (whole cortex → `mind`, each `atlas: regions` key → `<region>_mind`),
  `alignment_summary()`, `CONTROL_FEATURES`, `NEIGHBOURS_ENVIRONMENT` (the embedding environment,
  now used by two rules); rule `stimulus_controls`; `untrained_models_alignment` takes the new
  inputs and parameters.
- `docs/guides/additional_tests.md`, section 9, and `docs/reference/statistics.md`, section 8:
  settings, rules, outputs, the neighbour rule for single-number features and the q-value families.
  The results of the new seeds, regions and controls are to be added after the run on node5.

### Context

- Request: extend the untrained-models test with the additional checks of the authors' note
  `caption-scene-modello-non-addestrato.md` (paper repository), points 1–3; proposal approved by
  the developer on 2026-12-17.
- Files: `config/untrained_models.yaml`, `workflow/additional_tests/untrained_models/Snakefile`,
  `workflow/additional_tests/untrained_models/scripts/untrained_models.py`,
  `workflow/additional_tests/untrained_models/scripts/stimulus_features.py` (new),
  `docs/guides/additional_tests.md`, `docs/reference/statistics.md`, `docs/AI_USAGE.md`.
- Verification: dry run (19 jobs: 16 random embeddings for seeds 1–4, `stimulus_controls`, the
  test, the target). `stimulus_controls` run on the frontend (29 s): 1000 concepts per control,
  English lengths 26–96 (69 distinct values), Chinese 9–20 (12), histograms summing to 1. The test
  script run on the frontend with seed 0 only (17 min, 351 rows = 3 regions × 3 similarity types
  × 3 *k* × 13 runs): the published check passed in the whole cortex and in the regions, and the
  72 whole-cortex rows of the trained and seed-0 models are identical, in every column, to the
  previous `model_level_untrained_models.tsv`. The full run (seeds 1–4 need the GPU) is still to be
  done on node5.
