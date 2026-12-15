# 2026-12-14 — developer changelog

> *Written with AI assistance (Claude Code). See [`docs/AI_USAGE.md`](../../AI_USAGE.md).*

- One-off Shapes checks recorded in the statistics reference (documentation)
- Working copy of the advisor's manuscript and its changelog (documentation)
- Shapes checks as their own additional test; one-off checks removed (new feature, refactor, removal, documentation)
- Regional crossover at every neighbourhood size (new feature, documentation)
- Narratives nearest-neighbour test with related tasks controlled (new feature, documentation)
- Caption Scene test with untrained models (new feature, refactor, documentation)
- Solved items of the advisor's to-do index tracked in the manuscript copy (documentation)
- Untrained-models result added to the index of solved items (documentation)
- Dependence between the models of a family: new additional test (new feature, refactor, documentation)

---

## 10:40 — One-off Shapes checks recorded in the statistics reference

Kind: documentation

`docs/reference/statistics.md`, section 8, "Dependencies between the Narratives tasks", gains a
closing block "What sets the Shapes tasks apart: one-off checks outside the workflow". It records
the four supervisor's checks of 2026-12-10 that no rule computes: ISC on the story window of
`code/event_meta.json` versus the whole scan; the Shapes participants (overlap with other tasks,
prior viewing of the animation from the `condition` column of `participants.tsv`); acquisition
(per-task scanner and software from the BOLD sidecars, with the 18-task table); and the per-parcel
ISC z-profile of Shapes against the 16 other tasks by Yeo network. The three checks the workflow
already computes (Shapes similarity ranks, nearest-neighbour test and duration controls without
Shapes) are referenced, not repeated. The block states that its numbers are not reproducible from
the repository and may not enter the manuscript until an additional test computes them. The
earlier sentence "What makes them stand apart in the brain has not been tested" now points to the
block. No code or result changed.

### Context

- Request: save the Shapes checks, which until now existed only in the manuscript revision draft
  `.claude/llmmind_project/revision_draft.md` (outside the project, about to be deleted), in the
  project documentation; the developer noted that they should have been implemented in the workflow
  or the additional tests.
- Files changed: `docs/reference/statistics.md`, `docs/AI_USAGE.md` (date of its row), and the
  changelogs of the day.
- Verified: the numbers were copied from the draft's "Supervisor's checks on the Shapes units"
  section and compared with it; the three checks now in the workflow were compared with the
  existing text of section 8 to avoid duplicates.

---

## 11:20 — Working copy of the advisor's manuscript and its changelog

Kind: documentation

`llmmind_paper_temp/` (git-ignored by `.gitignore`) is now a git worktree of the advisor's
manuscript repository `llmmind_paper` on the new local branch `jonas-todo`, created from
`origin/neural-networks-rewrite` at `a4bbb2c` with its upstream unset, so that a plain `git push`
cannot reach the advisor's branch. A worktree rather than a copy, because the advisor's
`tools/check_numbers.py` compares the manuscript with the `main` branch through git. New file
`llmmind_paper_temp/CHANGELOG_jonas.md`: a detailed log of every change made there and why, with
an initially empty list of changed sections not yet reviewed. Its row is added to
`docs/AI_USAGE.md`. No project code or result changed.

### Context

- Request: work on the advisor's to-do list in a local copy while waiting for the advisor to say
  where the manuscript may be changed; keep a changelog more detailed than commits, with a list of
  sections not yet reviewed.
- Files changed: `llmmind_paper_temp/CHANGELOG_jonas.md` (new), `docs/AI_USAGE.md`, the changelogs
  of the day.
- Verified: `git worktree list` shows the worktree on `jonas-todo`; `git check-ignore` confirms
  that `llmmind_paper_temp/` is ignored by the project repository.

---

## 15:30 — Shapes checks as their own additional test; one-off checks removed

Kind: new feature, refactor, removal, documentation

The three checks on the Shapes tasks that the supervisor asked for and the workflow computes
(points 4, 6 and 7 of the supervisor's list: pair similarities, duration and length controls
without Shapes, nearest-neighbour test without Shapes) were spread over two tests. They now form
the new test `workflow/additional_tests/shapes_checks/`, writing to
`results/tests/shapes_checks/{similarity,duration_length_controls,nearest_neighbours}/`.

- New `shapes_checks/Snakefile`, target `all_shapes_checks`, five rules. Settings: the Shapes tasks
  are `config["unit_blocks"]["shapes"]` and the task order is the blocks then `unrelated_units`
  (`config/narratives_dependencies.yaml`); the Narratives TR is
  `config["repetition_times"]["narratives"]` (`config/duration_length_controls.yaml`).
- Point 4: new `scripts/similarity_ranks.py` (rule `shapes_similarity_ranks`) writes
  `similarity_ranks.tsv`, the 0–100 percentile rank of every ordered pair of tasks among the 153
  pairs of each source and similarity type (columns `task`, `other_task`, replacing
  `shapes_unit`, `unit` and the precomputed `reference_percentile_rank`).
  `plot_shapes_similarity.py` (moved with `git mv` from `narratives_dependencies/scripts/`) now
  draws, per similarity type, a 5 × 5 grid of 18 × 18 heatmaps (brain and the 24 language models,
  constrained layout, grey diagonal, white lines framing the Shapes rows and columns) instead of the
  heatmap of the Shapes rows only, and still draws the line plot used in the manuscript, computing
  the reference (mean rank of each other task with the 15 other non-Shapes tasks) from the full
  table.
- Point 6: `duration_length_controls.py` back to one run per dataset: `CHECKS`, the `check` column
  and the second loop removed; `--excluded_units` is now optional (`nargs = "*"`, default empty)
  and leaves tasks out of every dataset, skipping the published-coefficient check. The
  `duration_length_controls` rule no longer passes it nor loads `config/narratives_dependencies.yaml`;
  the new rule `shapes_duration_length_controls` runs the same script on Narratives with the Shapes
  tasks excluded.
- Point 7: `nearest_neighbour_tests()` and `require_published_p_values()` moved unchanged from
  `narratives_dependencies.py` into the new `scripts/nearest_neighbours.py` (rule
  `shapes_nearest_neighbours`; outputs `model_level_nearest_neighbours.tsv`,
  `summary_nearest_neighbours.tsv`, formerly `*_leave_out_nearest_neighbours.tsv`);
  `plot_nearest_neighbour_enrichment.py` moved with `git mv`, its input argument renamed to
  `--model_level_nearest_neighbours`.
- `narratives_dependencies`: the Snakefile has one rule and no pictures (rules
  `all_narratives_dependencies`, `plot_shapes_similarity`, `plot_nearest_neighbour_enrichment`
  removed; inputs `alignment_summary` and parameter `number_of_neighbours` dropped);
  `narratives_dependencies.py` loses `shapes_similarity_ranks()`, the nearest-neighbour functions,
  `SHAPES_BLOCK`, their arguments and imports. `similarity_matrices()` moved to
  `workflow/libraries/relabelled_rsa.py` with explicit arguments, used by both tests.
- Removed: the "one-off checks outside the workflow" block of `docs/reference/statistics.md`
  (points 1, 2, 3 and 5: time window, participants, acquisition, per-parcel ISC profile), at the
  developer's request; and the outdated outputs of the moved checks in
  `results/tests/narratives_dependencies/` (`*_leave_out_nearest_neighbours.tsv`,
  `shapes_similarity_ranks.tsv`, `pictures/`). The untracked scripts
  `docs/narratives_checks_p1_p2_p3.py` and `docs/narratives_isc_parcel_profile.py` and their output
  folders, created by another user, were left in place pending the developer's decision.
- Documentation: `docs/guides/additional_tests.md` (sections 2 and 3 reduced, new section 7, test
  table, leftover outputs), `docs/reference/statistics.md` (section 8), `docs/reference/workflow_implementation.md`
  (section 8.3), `docs/reference/study_overview.md` (reproduced analyses; the Shapes limitation now
  reports the nearest-neighbour result), `README.md` (layout), `config/narratives_dependencies.yaml`
  (header comment), `docs/AI_USAGE.md`.

### Context

- Request: the developer did not like how the Narratives additional checks were organised; keep
  only points 4, 6 and 7 of the supervisor's seven Shapes checks, remove the rest; for point 4
  use every language model, and keep the line plots the manuscript uses next to the new heatmaps.
- Files changed: `workflow/additional_tests/shapes_checks/` (new: `Snakefile`,
  `scripts/similarity_ranks.py`, `scripts/nearest_neighbours.py`; moved:
  `scripts/plot_shapes_similarity.py`, `scripts/plot_nearest_neighbour_enrichment.py`),
  `workflow/additional_tests/narratives_dependencies/{Snakefile,scripts/narratives_dependencies.py}`,
  `workflow/additional_tests/duration_length_controls/{Snakefile,scripts/duration_length_controls.py}`,
  `workflow/libraries/relabelled_rsa.py`, `config/narratives_dependencies.yaml`, and the
  documentation listed above.
- Verified: dry runs of the three Snakefiles; full runs of all three tests on the frontend
  (`shapes_checks` about 2 min, `duration_length_controls` 1.3 min, `narratives_dependencies`
  5.4 min, one core). Against the tables before the change: the nearest-neighbour tables are
  identical (144 and 6 rows, maximum difference 0); the Shapes pair ranks match all 2400 old rows
  exactly and the references recomputed in the plot script match to 7 × 10⁻⁵ (the old table's
  six significant digits); the duration tables without Shapes match the old `without shapes` rows;
  every table of the reduced `narratives_dependencies` and `duration_length_controls` equals the old
  `without none` rows. The Spearman line plot is the same as the manuscript's figure.

---

## 16:05 — Regional crossover at every neighbourhood size

Kind: new feature, documentation

The additional test `regional_crossover` read the stored nearest-neighbour files at their largest
*k* only (`read_stored_number_of_neighbours()`). It now runs once per configured *k* of each
dataset:

- `workflow/additional_tests/regional_crossover/Snakefile`: new `NEIGHBOURHOOD_SIZES` (from
  `config[dataset]["number_of_neighbours"]`, a scalar wrapped in a list, as
  `dataset_numbers_of_neighbours()` does in the main Snakefile); a `{k}` wildcard (`\d+`) in the
  outputs of both rules, now `regional_crossover_caption_scene_{k}NN.tsv`,
  `regional_crossover_caption_scene_families_{k}NN.tsv` and `regional_crossover_{dataset}_{k}NN.tsv`;
  both shell commands pass `--number_of_neighbours {wildcards.k}`.
- `regional_crossover_caption_scene.py` and `regional_crossover_region_vs_whole_cortex.py`: new
  required `--number_of_neighbours`; `load_neighbours(path, number_of_neighbours)` calls
  `read_nearest_neighbours(path, number_of_neighbours)`, which slices the stored top-*k* list
  (`slice_top_k_neighbours()`); `enrichment_matrix()` of the second script takes the *k* too. The
  chance expectation still uses the per-concept neighbour counts of the loaded files.
- `config/regional_crossover.yaml`: comment of `similarity_type` updated.
- Docs: `docs/reference/regional_crossover.md` (method, results at *k* = 5 and 25, limits),
  `docs/guides/additional_tests.md` (settings, outputs), `docs/reference/workflow_implementation.md`.
- Result: on Caption Scene the language models score higher than the vision models in the visual
  region only at *k* = 125 (A − C = −0.0624, interval excluding zero); at *k* = 25 the classes are
  about equal (A − C = −0.0168, [−0.1023, +0.0584]); at *k* = 5 no difference is detected.

### Context

- Request: the advisor's note `tabella-regionale-k25.md` (manuscript repo) asks for the Caption
  Scene cross table, its contrasts with bootstrap intervals, and the NSD visual-region rows at
  *k* = 5, 25 and 125, because the manuscript now reports *k* = 25 while this test was at 125 only.
  The developer approved the change and allowed it while S9 and S10 of the TODO file are still
  unapproved.
- Files changed: the four files above, the three documentation pages, `docs/AI_USAGE.md` (dates of
  their rows) and the changelogs of the day. The five old output files without the `_{k}NN`
  suffix were deleted from `results/tests/regional_crossover/`.
- Verified: dry run (9 jobs) and full run on the frontend (43 s); the five largest-*k* outputs are
  byte-identical to the previous files (`cmp`), and reproduce the manuscript's values (1.208,
  1.145, −0.0624, −0.0725). The model–model medians at *k* = 25 requested in the same note are
  already in `results/tsv_summaries/summary_model_model_alignment_scores.tsv` (no change needed).

---

## 16:30 — Narratives nearest-neighbour test with related tasks controlled

Kind: new feature, documentation

New additional test `workflow/additional_tests/narratives_block_neighbours/`:

- `Snakefile`: config `config/config.yaml` + `config/narratives_dependencies.yaml`, includes
  `additional_tests.smk`; target `all_narratives_block_neighbours`, one rule
  `narratives_block_neighbours` (numeric environment) with params `block_tasks`
  (`"<block>:<task>"` strings from `unit_blocks`), `shapes_tasks`, *k* (`narratives:
  number_of_neighbours`), similarity types, relabellings and seed from the main config.
- `scripts/block_neighbours.py`: builds the whole-cortex brain and model similarity matrices with
  `similarity_matrices()` of `workflow/libraries/relabelled_rsa.py`; `top_k()` takes the *k*
  nearest neighbours with an exclusion mask (`-inf`, `argpartition`); `shared_neighbours()`
  permutes the model matrix in rows and columns together (identity first, then the pipeline's
  stream from `draw_permutations()`) and counts the shared neighbours in total and for same-block
  pairs; two tests (`all candidates`, `own block excluded`) on two task sets (`all tasks`,
  `without shapes`); p as the empirical upper-tail p-value, q by BH per task set, test, pairs and
  similarity type; stops unless the `all tasks`/`all candidates`/`all` p-values match
  `all_model_brain_alignment_scores.tsv` within the tolerance used by `shapes_checks`; summary via
  `summarise_model_level()`.
- Outputs `model_level_block_neighbours.tsv`, `summary_block_neighbours.tsv`,
  `block_neighbours.tsv` in `results/tests/narratives_block_neighbours/`.
- Docs: `docs/guides/additional_tests.md` (table row, section 8), `docs/reference/statistics.md`
  (section 8, new paragraph and table), `docs/reference/workflow_implementation.md`, `README.md`
  (folder list).
- Result: the excess of shared neighbours comes from the same-block pairs (enrichment about 3,
  every model significant); the other pairs are at or below chance; with the own block excluded no
  model has q < 0.05 under any similarity type, on 18 or 16 tasks.

### Context

- Request: the advisor's note `vicinato-narratives-task-imparentati.md` (manuscript repo) asks
  whether the Narratives local alignment survives when related tasks are controlled; the developer
  approved a systematic additional test and allowed it while S9 and S10 of the TODO file are still
  unapproved. The note's 72-subset analysis was not needed, because the effect already disappears.
- Files changed: the two new files above, the four documentation pages, `docs/AI_USAGE.md` (two
  new rows), the changelogs of the day, and the header comment of
  `config/narratives_dependencies.yaml` (names the new test; approved by the developer).
- Verified: dry run and full run on the frontend (1 min 43 s, exit 0); the published model-level
  p-values on all tasks were reproduced (the script's check passed); the summary medians in
  `statistics.md` were checked against `summary_block_neighbours.tsv`.

---

## 16:16 — Solved items of the advisor's to-do index tracked in the manuscript copy

Kind: documentation

New `llmmind_paper_temp/notes/INDICE-risolto.md`, next to the advisor's
`notes/INDICE-da-fare.md`, in Italian like it. It follows the index's tiers and numbering and
records, for each item solved fully or in part, how it was solved (commits on `jonas-todo`,
additional tests of this project) and its result: tier 0 (commit and compilation, by the advisor),
tier 1 items 2 (`narratives_block_neighbours`, Spearman medians) and 3 (`regional_crossover` at
k = 5, 25, 125), tier 2 code repository (solved) and journal requirements (in part), each with
what is left. `INDICE-da-fare.md` itself is not changed.

### Context

- Request: the developer asked for a file next to `INDICE-da-fare.md` tracking the solved items,
  how they were solved and their results.
- Files changed: the new note, `llmmind_paper_temp/CHANGELOG_jonas.md`, `docs/AI_USAGE.md` (new
  row) and the changelogs of the day.
- Verified: every number copied from `docs/reference/statistics.md` (section 8) and
  `docs/reference/regional_crossover.md`; commits checked against `git log` of `jonas-todo`.

---

## 17:00 — Caption Scene test with untrained models

Kind: new feature, refactor, documentation

- `workflow/llm_nearest_neighbours/scripts/get_embeddings.py`: new optional
  `--random_initialisation_seed`; `load_model()` takes `random_initialisation_seed` and, when it is
  set, calls `torch.manual_seed()` and builds the model with
  `AutoModel.from_config(AutoConfig.from_pretrained(model_path))` (checkpoint dtype, as
  `dtype="auto"`; `TimmWrapperModel` creates the timm model with `pretrained=False`) instead of
  `from_pretrained`; raises if combined with `--quantization_method`. Without the option nothing
  changes; the main pipeline's `shell:` text is unchanged, so no job reruns.
- Refactor: `make_concept_index()` and `encode_brain_nearest_neighbours()` moved unchanged from
  `relabel_llm_similarity_and_compute_relabelled_llm_alignment_score.py` into
  `workflow/libraries/compute_relabelled_alignment.py`; the script imports them and no longer
  imports numpy.
- New test `workflow/additional_tests/untrained_models/`: `Snakefile` (target
  `all_untrained_models`; rule `untrained_embeddings`, GPU, embedding environment, output
  `results/tests/untrained_models/embeddings/{model}_seed{seed}_embeddings.parquet`; rule
  `untrained_models_alignment`, numeric environment) and `scripts/untrained_models.py`
  (`alignment_tests()`: model top-*k* on the brain's concept set, brain neighbours encoded, null
  from `compute_relabelled_common_neighbours_for_all_k()` for every *k* at once;
  `published_significance()`: published p and q of a trained model). Stops if a trained model's
  p-value differs from `all_model_brain_alignment_scores.tsv` by more than `PUBLISHED_TOLERANCE`.
  Output `model_level_untrained_models.tsv`.
- New `config/untrained_models.yaml`: `untrained_models` (`bloom_3b`, `gemma2_2b`, `dinov2_s`,
  `i21k_s`) and `random_initialisation_seeds` (`[0]`).
- Docs: `docs/guides/additional_tests.md` (table row, section 9), `docs/reference/model_embeddings.md`
  (section 2), `docs/reference/workflow_implementation.md`, `README.md` (folder list).

### Context

- Request: the advisor's note `caption-scene-modello-non-addestrato.md` (manuscript repo) asks for
  a control with randomly initialised models (2 language and 2 vision models of different
  families, standard library initialisation, everything else identical), starting with one seed
  on the whole cortex. The developer chose the models and approved the design, including the
  change to `get_embeddings.py` and the move into the library.
- Files changed: `get_embeddings.py`, `compute_relabelled_alignment.py`, the relabelling script,
  the three new files above, the four documentation pages, `docs/AI_USAGE.md` and the changelogs
  of the day.
- Verified: dry run of the new Snakefile (6 jobs); on the frontend CPU, `get_embeddings.py` with
  the option on three Caption Scene images (`dinov2_s`, `i21k_s`) and three captions
  (`gemma2_2b`): the same seed gives identical embeddings, another seed different ones, and both
  differ from the trained weights.
- Verified: `untrained_models.py` run on the frontend with the trained embeddings passed in place
  of the random ones (3 min 40 s on one core): every trained p-value matched the published one for
  all 3 similarity types, 3 *k* and 4 models, and the Spearman *k* = 25 enrichments equal the
  published ones (1.188, 1.183, 1.239, 1.213). The random embeddings themselves are not computed
  yet: the GPU run is left to the developer on node5.- Run: the developer ran the test on node5 (6 jobs, 4 min 53 s, exit 0). Result recorded in
  `docs/reference/statistics.md`, section 8, "Models with random weights": at *k* = 25 the random
  vision models are at chance, the random language models keep about half of the trained excess
  (Spearman 1.097 and 1.088 against 1.188 and 1.183, q = 0.078); at *k* = 125 every random model
  is above chance under Pearson and Spearman similarity.

---

## 17:56 — Untrained-models result added to the index of solved items

Kind: documentation

`llmmind_paper_temp/notes/INDICE-risolto.md`: new section for tier 1, item 1 (untrained model on
Caption Scene), with how the `untrained_models` test was run, the Spearman table of trained and
random enrichments (p; q) at k = 5, 25, 125, the reading at each k, and what is left (manuscript
text; seeds, regions and length/image controls, which the advisor's note asks for when the random
model is above chance, as the language models are).

### Context

- Request: the developer asked to add the results of item 1.1 to `INDICE-risolto.md`.
- Files changed: the note, `llmmind_paper_temp/CHANGELOG_jonas.md` and the changelogs of the day.
- Verified: every number copied from `docs/reference/statistics.md`, section 8, "Models with
  random weights".

---

## 19:20 — Dependence between the models of a family

Kind: new feature, refactor, documentation

New additional test `model_dependence` (`workflow/additional_tests/model_dependence/`), outside
the main pipeline. For every Benjamini-Hochberg family of the Spearman similarity on the whole
cortex (nearest neighbours at each *k* and RSA; the four datasets of the main run, Narratives
without the block `shapes` of `config/narratives_dependencies.yaml`, and Narratives and Nature
Stories at each depth of `config/layer_depth.yaml`: 30 families) it builds the relabellings ×
models matrix of null scores and writes three tables in `results/tests/model_dependence/`:

- `model_level_model_dependence.tsv`: score, null mean and SD, enrichment, p and q of each model;
- `summary_model_dependence.tsv`: one row per family: `summarise_model_level()` of score,
  enrichment and p, `tests_at_minimum_p`, `simes_p`, the single tests on the median and the mean
  score, and the shares of relabellings in which the numbers of tests with p < 0.05 and q < 0.05
  are 0, at least 1, at least the observed number, and all;
- `null_correlations.tsv`: median and range of the Pearson correlation between the null scores
  of two models, by pair of stimulus types and over all pairs.

Snakefile: rule `model_dependence`, one job per run and dataset (12 jobs, numeric environment,
`--excluded_block shapes=…` only for Narratives of the main run), and `gather_model_dependence`,
which joins the jobs' tables with `awk`. `config/layer_depth.yaml` is read with `yaml.safe_load`
instead of a `configfile:` line, because its `datasets` and `model_subset` keys would replace
those of the main config. No settings file of its own.

Script `scripts/model_dependence.py`: the nearest-neighbour nulls on all stimuli are the per-shuffle
sums of the main workflow's `relabelled_common_neighbours` files, and the observed sums come from
the summary table; the RSA nulls are recomputed by `relabelled_rsa_coefficients()`, which relabels
the brain matrix with the inverse permutation once per relabelling and multiplies its pairs by the
models × pairs matrix of ranks (about 7 ms per relabelling for 38 models and 1000 stimuli). On all
stimuli the published results are checked: nearest-neighbour p-values within 10⁻⁵; RSA
coefficients within 10⁻⁵ (`require_published_coefficient()`); RSA p-values between the values
without and with the relabellings whose coefficient is within `RSA_TIE_TOLERANCE` = 10⁻⁹ of the
observed one. Such ties exist on Nature Stories (55 pairs) and the pipeline counts them or not
according to floating-point rounding, so its counts cannot be reproduced exactly; where the test
computes a p-value itself it counts them as at least as large.

Refactor, to avoid copies of existing code:

- `workflow/libraries/compute_relabelled_alignment.py`: new
  `total_common_neighbours_and_null()`, the body of the loop of
  `shapes_checks/scripts/nearest_neighbours.py`, which now calls it;
- `workflow/libraries/relabelled_rsa.py`: `pair_ranks()` moved here from
  `narratives_dependencies/scripts/narratives_dependencies.py`, which imports it.

Neither library is imported by a script whose rule has a `code = code_version(...)` parameter, and
the tests' rules call their scripts from `shell:` blocks, so no existing rule reruns.

Documentation: `docs/guides/additional_tests.md` (section 10, table row),
`docs/reference/statistics.md` (section 8, "Dependence between the models of a family"),
`docs/reference/workflow_implementation.md`, `README.md`, `docs/AI_USAGE.md`. In
`docs/guides/running_and_troubleshooting.md`, section 2, `summarise_alignment_scores` is added to
the rules that track their code: it has the `code` parameter and was missing from the list.

### Context

- Request: I. Molineris asked for the numbers needed to rewrite the manuscript's argument on
  the dependence between the tests of one Benjamini-Hochberg family (per-model tables, the
  correlations between the models' null scores, one test per family, the null of the counts),
  as an additional test consistent with the project, without duplicating code and without
  triggering reruns.
- Files changed: the two new files, the two libraries and the two scripts above, the
  documentation pages listed, and the changelogs of the day.
- Verified: `shapes_checks/scripts/nearest_neighbours.py` and `narratives_dependencies.py`, run
  after the refactor into a temporary folder, give tables identical to the existing ones (2 and 4
  files, `cmp`).
- Verified: every family on all stimuli passes the checks against the published results; the
  Narratives families without Shapes equal `results/tests/shapes_checks/nearest_neighbours/`
  (17 tests with p < 0.05, 14 with q < 0.05, same enrichments). The saved nearest-neighbour
  nulls of two Caption Scene language models (every *k*) and of one vision model (*k* = 25)
  were recomputed from the embeddings with seed 37 and are equal in all 10,000 relabellings.
- Verified: the tables of a first run, with a slower RSA null (the whole relabelled matrix
  against the models' whole matrices), equal those of the final script in every column.
- Run: the requester's account cannot start the project's Snakemake (some files of the base
  environment are readable by their owner only), so the 12 jobs were run with the commands of
  the rule in the numeric environment (under 3 min each for Caption Scene and NSD, 6–17 s for the
  others) and their tables placed in `results/tests/model_dependence/` with the layout of the
  Snakefile. The Snakefile itself was checked with a dry run in a temporary copy (12 + 3 + 1 jobs).
