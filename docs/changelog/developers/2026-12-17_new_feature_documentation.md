# 2026-12-17 — developer changelog

> *Written with AI assistance (Claude Code). See [`docs/AI_USAGE.md`](../../AI_USAGE.md).*

- Untrained-models test: five seeds, visual and language regions, stimulus controls (new feature, documentation)
- Same x-axis label spacing in every figure; legend on the right where it fits; 4-pt text at the data (new feature, documentation)
- Results of the extended untrained-models test recorded (documentation)
- Shorter label for the RSA null line, so that every story-dataset legend fits on the right (new feature, documentation)
- Table of where each main-pipeline module writes its results (documentation)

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

---

## 12:30 — Same x-axis label spacing in every figure; legend on the right where it fits

Kind: new feature, documentation

Every figure with one x-axis label per model was 190 × 85 mm whatever the number of models, so
the labels were 4.6 mm apart on Caption Scene (38 models) and 7.4 mm on the story datasets (24),
and the legend below the axes took height. Requested by the developer: one spacing for every
figure, the one that fits Caption Scene in the manuscript's text width.

- `workflow/libraries/visualisation_utils.py`:
  - new constants `TEXT_WIDTH` (160 mm), `ANNOTATION_FONT_SIZE` (4 pt), `X_TICK_SPACING` (3.6 mm),
    `AXES_HEIGHT` (31 mm), `X_LIMIT_PADDING` (0.5 label spacings, was −0.6 / +0.4),
    `PANEL_GAP` (6 mm), `FIGURE_MARGIN` (80 mm), `FIGURE_PAD` (1 mm), `LEGEND_GAP` (2 mm);
    `MODEL_FIGURE_SIZE` and `LEGEND_COLUMNS` removed;
  - `create_model_figure()` returns `plt.subplots()` without a layout engine; new `size_axes(fig,
    axes, number_of_ticks)` sets the figure size and places the panels side by side, each
    (number_of_ticks − 1 + 2 × padding) × spacing wide and `AXES_HEIGHT` high, and sets the
    x-limits; `style_model_axes()` calls it with the number of models;
  - `add_legend()` only creates the figure legend; new `place_legend(fig)`, called by
    `save_figure()` for figures without a layout engine, anchors it to the right of the union of
    the axes' tight boxes and, if the figure's tight box is then wider than `TEXT_WIDTH`, recreates
    it below the axes with the largest number of columns whose width fits the axes;
  - `save_figure()` crops figures without a layout engine (`bbox_inches = "tight"`,
    `pad_inches = FIGURE_PAD`); figures with constrained layout (heatmaps, model-size plots, ISC
    profiles) are saved as before;
  - significance asterisks at `ANNOTATION_FONT_SIZE`, `SIGNIFICANCE_ROW_OFFSET_POINTS` =
    `ANNOTATION_FONT_SIZE`, tick-label pad `5 + 2 × offset` (13 pt, was 19).
- `workflow/additional_tests/shapes_checks/scripts/plot_shapes_similarity.py`: the line plot uses
  `plt.subplots(1, 2, sharey = True)` and `size_axes()` with the 16 other tasks, `add_legend()`
  instead of its own `fig.legend()` (`LEGEND_COLUMNS = 6` removed), and the title placed
  `SUPTITLE_OFFSET` (6 mm) above the axes; `FULL_WIDTH` no longer imported.
- `workflow/additional_tests/shapes_checks/scripts/plot_nearest_neighbour_enrichment.py`: change
  labels at `ANNOTATION_FONT_SIZE`.
- `docs/reference/statistics.md`, section 7: printed size, spacing and legend rules. It also
  corrects the claim that 7 pt is the journal's minimum: its guide for authors gives none.
- The plot rules have no `code_version` parameter: rerun them with `--forcerun` (user changelog).

### Context

- Request: the developer asked for the legend on the right of the plots, smaller numbers inside
  the plots (4 pt, not rotated) and one x-axis label spacing for every figure, taken from
  Caption Scene at the text width; approach recorded and approved in S10 of the project TODO list.
- Files: `workflow/libraries/visualisation_utils.py`,
  `workflow/additional_tests/shapes_checks/scripts/plot_shapes_similarity.py`,
  `workflow/additional_tests/shapes_checks/scripts/plot_nearest_neighbour_enrichment.py`,
  `docs/reference/statistics.md`, `docs/AI_USAGE.md`.
- Verification: test figures drawn into a scratch folder from the real inputs with the rules'
  commands. At 3.7 mm the Caption Scene RSA plot was 161.1 mm wide (wider y tick labels), so the
  spacing is 3.6 mm: Caption Scene RSA 157.5 mm (legend below, 4 columns); at 3.7 mm Narratives
  enrichment 159.6 mm and NSD 126.1 mm, both with the legend on the right; Shapes enrichment
  105.0 mm and percentile-rank plot 137.2 mm, legends below; the Shapes heatmap keeps its size.
  Checked by eye: no overlap of model names or family names; at 4 pt neighbouring change labels
  of equal height in the Shapes enrichment plot touch.

---

## 15:30 — Results of the extended untrained-models test recorded

Kind: documentation

`docs/reference/statistics.md`, section 8, "Models with random weights": the seed-0 table is
replaced by the five-seed results (whole cortex and visual region, *k* = 25 and 125, Spearman),
with bullets on seed variability, the language region, cosine and Pearson similarity, and the
stimulus controls. Over five seeds the random language models keep 68% and 74% of the trained
excess in the whole cortex at *k* = 25 (seed 0: 48% and 52%).

### Context

- Request: the developer asked to check the outputs of the run on node5.
- Files: `docs/reference/statistics.md`.
- Verification: `model_level_untrained_models.tsv` has 783 rows (3 regions × 3 similarity types
  × 3 *k* × 29 runs) and no missing value except the seed of trained and control rows; its seed-0
  whole-cortex rows equal the first run; the run's log ends with 15 of 15 steps done, so the
  published check passed in every region. Every number in the new text was compared with the
  table.

---

## 15:30 — Shorter label for the RSA null line

Kind: new feature, documentation

`workflow/libraries/visualisation_utils.py`: `SPEARMAN_NULL_LABEL` is now "Null expectation (ρ = 0)"
(was "Null expectation (no rank correlation)"). With the long label, `place_legend()` measured the
Narratives and Nature Stories RSA figures wider than `TEXT_WIDTH` with the legend on the right, and
put the legend below (about 105 × 86 mm). With the short one they are 145.5 × 71.0 and
147.6 × 71.0 mm with the legend on the right. `docs/reference/statistics.md`, section 7: figure widths
and the label, plus a Changes entry.

### Context

- Request: the developer asked for the largest pictures to fill the text width, and chose to shorten
  the label when asked.
- Files: `workflow/libraries/visualisation_utils.py`, `docs/reference/statistics.md`.
- Verification: `--forcerun plot_spearman_alignment plot_similarity_comparison_spearman_lineplot`
  on the frontend, 37 of 37 steps done; the PDF sizes were read from their MediaBox and one PNG was
  inspected (legend on the right, new label). The four RSA pictures were copied into the paper
  worktree.

---

## 16:43 — Table of where each main-pipeline module writes its results

Kind: documentation

`README.md`, "Outputs": new table with one row per main-pipeline module (dataset processing,
`isc_nearest_neighbours`, `llm_nearest_neighbours`, `llm_mind_alignment`, `llm_llm_alignment`,
`spearman_alignment`, `alignment_summaries`, `visualisation`) and the documentation check: its
Snakefile, the `results/` folders and tables it writes, and the reference page and section with its
method and results. It mirrors the per-test table of `docs/guides/additional_tests.md`; the
existing per-file list below it is unchanged.

### Context

- Request: the developer asked for a list of where each main-pipeline result is, like the one in
  the additional-tests guide.
- Files: `README.md`, `docs/AI_USAGE.md`.
- Verification: each module's outputs were read from the `output:` directives of its Snakefile and
  the `processing_output_dir` keys of `config/config.yaml`, and compared with the folders in
  `results/`; the section numbers were checked against the headings of the linked pages.
