# 2026-12-11 — developer changelog

> *Written with AI assistance (Claude Code). See [`docs/AI_USAGE.md`](../../AI_USAGE.md).*

- Shapes checks: nearest-neighbour enrichment and duration control without the Shapes units (new_feature, documentation)
- Shapes checks: similarity ranks of the Shapes units, heatmaps and line plots (new_feature, documentation)
- Shapes ranks: scale explained (documentation)
- Shapes ranks: reference computation and ties explained (documentation)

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
