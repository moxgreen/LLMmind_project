# 2026-12-11 — developer changelog

> *Written with AI assistance (Claude Code). See [`docs/AI_USAGE.md`](../../AI_USAGE.md).*

- Shapes checks: nearest-neighbour enrichment and duration control without the Shapes units (new_feature, documentation)
- Shapes checks: similarity ranks of the Shapes units, heatmaps and line plots (new_feature, documentation)
- Shapes ranks: scale explained (documentation)
- Shapes ranks: reference computation and ties explained (documentation)
- Shapes figures: titles and labels (bugfix)
- Narratives dependency pictures in their own directory (refactor)
- Shapes checks: enrichment line plot with and without the Shapes units (new_feature, documentation)
- Shapes enrichment plot: change in enrichment beside each arrow (new_feature, documentation)
- Narratives tasks instead of units in plots and documentation (bugfix, documentation)

---

## 10:30 — Shapes checks: nearest-neighbour enrichment and duration control without the Shapes units

Kind: new_feature, documentation

- `workflow/additional_tests/narratives_dependencies/scripts/narratives_dependencies.py`:
  `nearest_neighbour_tests()` adds `enrichment = observed/null.mean()` (sum of common neighbours
  over the mean of the relabelled sums, the definition of `compute_model_alignment_enrichment()`);
  `leave_out_nearest_neighbours()` keeps the column and `main()` passes it to
  `summarise_model_level()`. `model_level_leave_out_nearest_neighbours.tsv` and
  `summary_leave_out_nearest_neighbours.tsv` gain the columns; no other value changes.
- `workflow/additional_tests/duration_length_controls/Snakefile`: also loads
  `config/narratives_dependencies.yaml` and passes `config["unit_blocks"]["shapes"]` as the new
  parameter `excluded_units` (`--excluded_units`).
- `workflow/additional_tests/duration_length_controls/scripts/duration_length_controls.py`:
  `analyse()` takes `excluded`, drops those units after `brain_matrix()` (returns `None` when a
  dataset has none of them), and checks the published coefficient and copies `published_p` only
  when nothing is excluded; BH skips the columns that are missing. `mean_isc_associations()` takes
  the check label. `main()` runs each dataset with `[]` and with the excluded units and keeps
  `stimuli.tsv` from the all-units run. New constant `CHECKS` labels the runs `without none` /
  `without shapes`, as the dependency test does. `model_level_partial_rsa.tsv`,
  `brain_duration.tsv` and `mean_isc_associations.tsv` gain a `check` column (second column).
- Documentation: `docs/guides/additional_tests.md` (sections 2 and 3, outputs and settings) and
  `docs/reference/statistics.md` (section 8: enrichment in the without-Shapes nearest-neighbour
  table, new paragraph and table for the duration control on 16 units).

### Context

- Request: checks 6 and 7 of the supervisor's checks on the Shapes units, run as a one-off script
  on 2026-12-10, had to be computed by the workflow before entering the manuscript; the developer
  approved the proposal for both. Check 4 is the next entry.
- Files changed: the three workflow files above, the two documentation pages, `docs/AI_USAGE.md`,
  this changelog and the user changelog of the day.
- Verified: both tests rerun with `--forceall` on the frontend. The all-units rows are unchanged
  (the published-coefficient and published-p-value checks passed; the Narratives and Nature Stories
  partial RSA counts and the brain-duration and mean-ISC rows match the previous tables). The
  without-Shapes results reproduce the one-off script of 2026-12-10: median enrichment
  1.09 / 1.16 / 1.37 and 17 / 14 Spearman models at p / q < 0.05; plain RSA median ρ
  0.018 / 0.006 / 0.155 and no partial RSA with q < 0.05; brain-duration ρ −0.097 / −0.165 / −0.123;
  mean ISC against duration ρ = 0.28, p = 0.30.

---

## 11:30 — Shapes checks: similarity ranks of the Shapes units, heatmaps and line plots

Kind: new_feature, documentation

- `workflow/additional_tests/narratives_dependencies/scripts/narratives_dependencies.py`: new
  function `shapes_similarity_ranks(units, matrices, blocks, args)`: for each similarity type and
  source (`brain` and every language model), `rankdata` of the 153 upper-triangle similarities
  scaled to `100*(rank - 1)/(pairs - 1)`, squared with `to_square`; rows for each Shapes unit
  against the 16 other units (block order of `unit_blocks`, then `unrelated_units`), with the
  reference `reference_percentile_rank` (row mean of the other units' sub-matrix over the 15
  off-diagonal entries). New argument `--shapes_similarity_ranks`; `main()` writes the table.
- New `workflow/additional_tests/narratives_dependencies/scripts/plot_shapes_similarity.py`
  (visualisation environment, no scipy): per similarity type, `plot_heatmap()` (rows: brain, then
  models in `model_sort_key` order, two rows each; `SEQUENTIAL_COLOURMAP`, 0–100) and
  `plot_lines()` (one panel per Shapes unit, shared y; model lines in `FAMILY_COLOURS`, seven
  Okabe-Ito colours, shaded by `shade()` from 35% white for the smallest to 45% black for the
  largest model of a family; brain black; reference lines dashed grey for the mean over models and
  dotted black for the brain). Model order and shades need `--model_parameters`.
- `workflow/additional_tests/narratives_dependencies/Snakefile`: new default target rule
  `all_narratives_dependencies`, new output `shapes_similarity_ranks`, new rule
  `plot_shapes_similarity` (wildcard `similarity_type`, conda
  `../../visualisation/envs/visualisation_environment.yaml`).
- Documentation: `docs/guides/additional_tests.md`, section 2, and `docs/reference/statistics.md`,
  section 8 (new paragraph and table on the Shapes ranks).

### Context

- Request: check 4 of the supervisor's checks on the Shapes units. The developer replaced the
  proposed 18 × 18 matrices with one heatmap (Shapes rows per model, other units as columns) and
  two line plots per similarity type, every language model, ranks instead of raw similarities
  (raw values differ in scale across models and the brain), the brain added, a reference line per
  unit, and family colours with shades by size.
- Files changed: the three workflow files above, the two documentation pages, `docs/AI_USAGE.md`
  and the changelogs of the day.
- Verified: the test ran on the frontend (11 min, 2 cores); the table has 2400 rows (3 similarity
  types × 25 sources × 2 Shapes units × 16 units); the Spearman and cosine figures were inspected.
  Every earlier output of the test is unchanged in value (the published-value checks passed).

---

## 12:00 — Shapes ranks: scale explained

Kind: documentation

- `docs/reference/statistics.md`, section 8: the Shapes paragraph states that `percentile_rank` is
  the rank of the pair among all 153 pairs of a source, `100*(rank - 1)/152`, not a rank within
  the Shapes unit's row (1–17), and why: a row-wise rank fixes the nearest unit at the top and the
  reference at the middle, and the RSA correlates the ranks of all pairs. New `## Changes` entry.
- `docs/guides/additional_tests.md`, section 2: the `shapes_similarity_ranks.tsv` entry says the
  same in one line and links to the reference page.

### Context

- Request: the developer asked why the ranks run from 0 to 100 rather than over the 17 other
  units, accepted the explanation and asked for it to be documented.
- Files changed: the two pages above and the
  changelogs of the day.
- Verified: the formula matches `shapes_similarity_ranks()` in `narratives_dependencies.py`.

---

## 12:20 — Shapes ranks: reference computation and ties explained

Kind: documentation

- `docs/reference/statistics.md`, section 8: the Shapes paragraph states that the 153 pairs are
  ranked with the Shapes pairs included (`rankdata`, average ranks for ties), that the reference of
  unit *c* is the mean of its ranks with the 15 other non-Shapes units, per source, then averaged
  over the 24 models (`reference.loc[models].mean()` in `plot_lines()`), and that raw similarities
  are never averaged. New `## Changes` entry.

### Context

- Request: the developer asked what "average ranks for ties" means and how the reference line is
  computed, then asked that it be in the documentation.
- Files changed: the page above and the changelogs of the day.
- Verified: against `shapes_similarity_ranks()` in `narratives_dependencies.py` and `plot_lines()`
  in `plot_shapes_similarity.py`.

---

## 13:50 — Shapes figures: titles and labels

Kind: bugfix

- `workflow/additional_tests/narratives_dependencies/scripts/plot_shapes_similarity.py`: the
  titles used the level `"Brain and model"`, which is none of the shared levels; both now call
  `plot_title(CONCEPT_LEVEL, ...)` (imported from `libraries.visualisation_utils`), and
  `plot_heatmap()` prefixes the quantity with `"heatmap of the "`. `QUANTITY` becomes "brain and
  model similarity percentile rank of the Shapes tasks to the other tasks", `RANK_LABEL`
  "Similarity percentile rank among all task pairs (0-100)", and the new constant
  `OTHER_TASK_LABEL` ("Other Narratives task") replaces the x-axis label "Other Narratives unit"
  in both plots. The plotted values, the TSV columns (`shapes_unit`, `unit`) and the config key
  `unit_blocks` are unchanged.
- `docs/guides/additional_tests.md`, section 2: the figure entries say the plots call the units
  tasks; new `## Changes` entry.

### Context

- Request: the developer asked for the titles of the new plots to follow the construction of the
  other plots, then pointed out that the heatmap shows a percentile rank rather than a rank, that
  its title did not say it is a heatmap, and that "tasks" is the Narratives term for the units.
- Files changed: the script and the guide above, and the changelogs of the day (renamed to add
  `bugfix`).
- Verified: `plot_shapes_similarity` rerun for the three similarity types (`--forcerun`); the
  cosine heatmap and Spearman line plot were inspected. The run also drew the three
  `nearest_neighbour_enrichment_lineplot_*.png` of the new `plot_nearest_neighbour_enrichment` rule,
  which was being added to the same Snakefile at the same time and is not part of this change.

---

## 13:55 — Shapes checks: enrichment line plot with and without the Shapes units

Kind: new_feature, documentation

- New `workflow/additional_tests/narratives_dependencies/scripts/plot_nearest_neighbour_enrichment.py`
  (visualisation environment): reads `model_level_leave_out_nearest_neighbours.tsv`, keeps one
  similarity type, sorts the `without none` and `without shapes` rows with `sort_models()` and
  checks that both cover the same models. One figure in the main enrichment line plot's layout
  (`create_model_figure`, `add_null_line` at 1, `style_model_axes` with family annotations and the
  p/q asterisks of the `without shapes` rows): the two enrichment lines (open and filled circles,
  `NEUTRAL_COLOUR`), an `annotate` arrow per model from the all-units to the without-Shapes value,
  no error bars, linear y-axis from `data_fitted_ylim()` over both lines and 1.
- `workflow/additional_tests/narratives_dependencies/Snakefile`: new constant
  `NEAREST_NEIGHBOUR_ENRICHMENT_LINEPLOT`, new rule `plot_nearest_neighbour_enrichment` (wildcard
  `similarity_type`, params `model_parameters` and `narratives: number_of_neighbours`), its outputs
  added to `all_narratives_dependencies`.
- No change to `narratives_dependencies.py` or to its tables.
- Documentation: `docs/guides/additional_tests.md`, section 2 (rules and outputs, new `## Changes`
  entry).

### Context

- Request: check 7 of the supervisor's checks; the developer asked for a line plot of the
  enrichment as in the main pipeline, then chose both enrichments in one plot, no error bars, an
  arrow per model from the all-units to the without-Shapes value (rather than a plot of the
  difference, which would lose the significance and the enrichment = 1 reference).
- Files changed: the two workflow files above, the guide, `docs/AI_USAGE.md` and the changelogs of
  the day.
- Verified: the dry run scheduled only the three plot jobs; the three figures were built and the
  Spearman and cosine ones inspected: every model drops without Shapes, and the Spearman asterisks
  give 17 models at p < 0.05 and 14 at q < 0.05, as in `summary_leave_out_nearest_neighbours.tsv`.

---

## 14:00 — Narratives dependency pictures in their own directory

Kind: refactor

- `workflow/additional_tests/narratives_dependencies/Snakefile`: new constant
  `PICTURES_DIR = f"{OUTPUT_DIR}/pictures"`; `SHAPES_SIMILARITY_HEATMAP`,
  `SHAPES_SIMILARITY_LINEPLOT` and `NEAREST_NEIGHBOUR_ENRICHMENT_LINEPLOT` now point to
  `PICTURES_DIR/shapes_similarity_heatmaps/`, `shapes_similarity_lineplots/` and
  `nearest_neighbour_enrichment_lineplots/` (plural subdirectory names, as in the main
  `results/pictures/`). File names are unchanged; the tables stay in `OUTPUT_DIR`.
- The layer-depth test is unchanged: its model-size plots are written by the inner run of the main
  workflow to `depth_<D>/results/pictures/model_size_lineplots/`, and the developer chose to leave
  them there. The other tests draw no pictures.
- Documentation: `docs/guides/additional_tests.md`, section 2 (outputs split into tables and
  pictures), and `docs/reference/statistics.md`, section 8 (figure paths); new `## Changes`
  entries in both.

### Context

- Request: the developer asked that every test keep its pictures in a `pictures/` directory of the
  test folder, in one subdirectory per kind of plot; approved for the Narratives dependency test,
  declined for the layer-depth test.
- Files changed: the Snakefile and the two pages above, `docs/AI_USAGE.md` and the changelogs of
  the day.
- Verified: `snakemake -s workflow/additional_tests/narratives_dependencies/Snakefile --use-conda`
  drew the nine pictures at the new paths (only the two plotting rules ran); the nine old PNGs in
  `results/tests/narratives_dependencies/` were deleted.

---

## 14:32 — Shapes enrichment plot: change in enrichment beside each arrow

Kind: new_feature, documentation

- `workflow/additional_tests/narratives_dependencies/scripts/plot_nearest_neighbour_enrichment.py`:
  in the arrow loop, a second `ax.annotate` writes `end - start` (without-Shapes minus all-units
  enrichment, `+.2f` with a true minus sign) 4 points to the right of the arrow's midpoint, size 7,
  in the new constant `CHANGE_COLOUR = "red"` (the developer asked for red for readability).
- Documentation: `docs/guides/additional_tests.md`, section 2 (output description, new `## Changes`
  entry).

### Context

- Request: the developer asked to also show the difference between the two series, written near
  each arrow. Earlier the same day a y-axis change to the main enrichment plots' symlog axis was
  made and, at the developer's request, reverted; it is not recorded as a change.
- Files changed: the script above, the guide and the changelogs of the day.
- Verified: the three figures rebuilt with `--forcerun plot_nearest_neighbour_enrichment`; the
  cosine figure inspected: labels match the table (e.g. gemma_7b −0.28, 1.36 → 1.09).

---

## 15:00 — Narratives tasks instead of units in plots and documentation

Kind: bugfix, documentation

- `workflow/additional_tests/narratives_dependencies/scripts/plot_nearest_neighbour_enrichment.py`:
  the title ("… with and without the Shapes tasks"), the asterisk line and the two legend labels
  ("All 18 tasks", "Without the Shapes tasks (16 tasks)") say tasks instead of units. Variable
  names, the `units` column read from the table and every table are unchanged.
- `docs/reference/statistics.md` (section 8), `docs/guides/additional_tests.md` (sections 2 and 3)
  and `docs/reference/study_overview.md`: "unit(s)" becomes "task(s)" outside code spans, in the
  body only (the `## Changes` sections keep their wording). The heading becomes "Dependencies
  between the Narratives tasks" (only `study_overview.md` names it, by its title). Column names
  are kept in backticks (`units`, `one unit per block`); one sentence in each page says that the
  tables, settings and code call the tasks units. Cases covering both datasets become "stories"
  (Nature Stories count) or "stimuli" (`without none` in the duration and length test). The
  sentence in the guide saying that the Shapes figures call the units tasks is removed.
- Not changed, at the developer's choice: the table columns and values (`units`, `unit`,
  `shapes_unit`, `one unit per block`, `unit_distinctness.tsv`, `stimuli.tsv` `unit`), the config
  keys (`unit_blocks`, `unrelated_units`), `--excluded_units` and the code identifiers.

### Context

- Request: after the Shapes plots were relabelled, the developer pointed out that "units" was used
  for the Narratives tasks elsewhere too; of the four places listed (plot text, tables, config and
  code, documentation), the developer chose the plot text and the documentation.
- Files changed: the script and the three pages above, `docs/AI_USAGE.md` and the changelogs of
  the day.
- Verified: `plot_nearest_neighbour_enrichment` rerun with `--forcerun` (3 PNGs); the cosine plot
  was inspected. `grep` finds no "unit" outside code spans in the bodies of the three pages.
