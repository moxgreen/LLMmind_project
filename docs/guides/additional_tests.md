# Additional tests

> *Written with AI assistance (Claude Code). See [`docs/AI_USAGE.md`](../AI_USAGE.md).*

The additional tests are analyses outside the main pipeline: sensitivity tests whose
results are quoted in the reference pages. They never run with the main workflow: none is included
in `workflow/Snakefile` or in its `rule all`, and a normal run neither builds nor changes them.

Every test follows the same layout:

- **code** in `workflow/additional_tests/<test>/`, with its own `Snakefile` and its scripts in
  `scripts/`;
- **settings** in an overlay `config/<test>.yaml`, added on top of `config/config.yaml` (the image
  overlap and the model-dependence test have no settings of their own);
- **outputs** only under `results/tests/`, so no main result is touched. A table with one row per
  model (and per check, condition or draw) is named `model_level_<name>.tsv`; the table that
  summarises it over the models (median, minimum and maximum of each score, number of tests,
  tests with p < 0.05 and q < 0.05) is named `summary_<name>.tsv`, with the same `<name>`.

Run each test from the project root, with the base environment active, by passing its Snakefile
to Snakemake. The tests read the main pipeline's outputs (brain results, embeddings,
nearest-neighbour files, summary tables), so run the main pipeline first; a test whose inputs are
missing stops. The tests other than the layer-depth test share the numeric environment of the main pipeline
(`workflow/llm_mind_alignment/envs/`), so they build no new environment, and their common
definitions are in `workflow/additional_tests/additional_tests.smk`.

| Test | Snakefile | Method and results |
|---|---|---|
| Layer-depth test | `workflow/additional_tests/layer_depth/Snakefile` | [`model_embeddings.md`](../reference/model_embeddings.md), section 3 |
| Narratives dependency test | `workflow/additional_tests/narratives_dependencies/Snakefile` | [`statistics.md`](../reference/statistics.md), section 8 |
| Duration and length test | `workflow/additional_tests/duration_length_controls/Snakefile` | [`statistics.md`](../reference/statistics.md), section 8 |
| Similarity-type test | `workflow/additional_tests/similarity_type_check/Snakefile` | [`statistics.md`](../reference/statistics.md), section 8 |
| Image overlap test | `workflow/additional_tests/image_overlap/Snakefile` | [`fmri_preprocessing.md`](../reference/fmri_preprocessing.md), "Overlap between the Caption Scene and NSD images" |
| Regional crossover test | `workflow/additional_tests/regional_crossover/Snakefile` | [`regional_crossover.md`](../reference/regional_crossover.md) |
| Shapes checks | `workflow/additional_tests/shapes_checks/Snakefile` | [`statistics.md`](../reference/statistics.md), section 8 |
| Related-tasks neighbour test | `workflow/additional_tests/narratives_block_neighbours/Snakefile` | [`statistics.md`](../reference/statistics.md), section 8 |
| Untrained-models test | `workflow/additional_tests/untrained_models/Snakefile` | [`statistics.md`](../reference/statistics.md), section 8 |
| Model-dependence test | `workflow/additional_tests/model_dependence/Snakefile` | [`statistics.md`](../reference/statistics.md), section 8 |
| Hemodynamic shift test | `workflow/additional_tests/hemodynamic_shift/Snakefile` | [`fmri_preprocessing.md`](../reference/fmri_preprocessing.md), "Limitation: the hemodynamic delay" |

**Running the tests.** `<test>` is the name of the test's folder, as in its Snakefile path above:

```bash
# run the test where its outputs are missing or outdated
snakemake -s workflow/additional_tests/<test>/Snakefile --use-conda --cores <N>

# recompute the test's results even if up to date
snakemake -s workflow/additional_tests/<test>/Snakefile --use-conda --cores <N> --forceall

# dry run
snakemake -s workflow/additional_tests/<test>/Snakefile --use-conda --cores <N> -n
```

To run every test, run each Snakefile in turn, the layer-depth test last. The tests other
than the layer-depth test take about 13 min in all on one core (frontend, 2026-11-26, before the
Shapes checks were added); the
layer-depth test needs the GPU, so run it on node5 with `--resources gpu=1` when it has something
to compute.

**Rerunning.** A test reruns when one of its outputs is missing, one of its inputs is newer (for
example after a rerun of the main pipeline) or one of its settings changes (they are rule
parameters). Snakemake does not see edits to a test's script: after such an edit add `--forceall`; each
test's Snakefile holds only its own rules, so nothing of the main
pipeline is recomputed. How Snakemake decides what to rerun
in general is in the [running guide](running_and_troubleshooting.md), section 2.

## 1. Layer-depth test

The test reads the 24 language models of the main analysis (five BLOOMZ, the 16 Gemma models
that are not commented out in `config/config.yaml`, three OpenLLaMA) at a chosen relative depth instead of their last
layer, on Narratives and Nature Stories, and computes the brain-model nearest-neighbour alignment and the
Spearman RSA (whole cortex and language region) and the model-size analysis (whole cortex). Why and how the layer is chosen is in
[`model_embeddings.md`](../reference/model_embeddings.md), section 3.

**Running it.** On node5, which has the GPU:

```bash
snakemake -s workflow/additional_tests/layer_depth/Snakefile --use-conda --cores 4 --resources gpu=1
```

**Settings.** `config/layer_depth.yaml` holds the depths (`relative_depths`, now
0.25, 0.5, 0.67 and 0.75), the datasets and the models (`model_subset`); the inner runs add it
on top of `config/config.yaml` without changing it.

**What a depth job does.** The Snakefile has one rule, `run_layer_depth`, with one job per
depth *D* (in percent). Each job reserves 4 cores and the GPU, so the depths run one after the
other, and:

1. links `results/tests/layer_depth/depth_<D>/` to the project's `config/`, `resources/` and
   `workflow/`, and its `results/mind/<dataset>` and `results/language_mind/<dataset>` to the main
   brain results of every dataset of the test, so the brain side is reused, not recomputed or copied
   (`ln -T` stops the job if a real directory is in the way);
2. runs the main workflow in that directory (`snakemake --directory …`) with
   `--config relative_depth=<D/100>` (`relative_depth` is null in `config/config.yaml`),
   `--conda-prefix` set to the project's environments (without it Snakemake would build new ones
   inside the test directory), and `--allowed-rules` listing only the model-side rules:
   `get_embeddings`, `compute_llm_nearest_neighbours`, the alignment, relabelling,
   hypergeometric and empirical p-value and Spearman rules, the two aggregations and the
   model-size rule `plot_alignment_enrichment_model_size`. Since the
   brain results and `resources/` are links, a brain, ISC, stimulus or download job would write
   into the main ones; with this list such jobs are never scheduled, the existing brain files
   are plain inputs, and a missing one stops the run.

A full depth is 1540 jobs (24 models, two datasets), all model-side. Without OpenLLaMA (1348
jobs) a depth took 1 h 10 min to 1 h 25 min on node5, and the three OpenLLaMA models add 3–6 min
per depth; the four depths run one after the other, about 5 h 30 min in all.

**Outputs.** All the test's outputs are in `results/tests/layer_depth/`. Each depth's results
go to `results/tests/layer_depth/depth_<D>/results/` with the
main workflow's file names (the depth is only in the directory name); its summary tables are in
`results/tests/layer_depth/depth_<D>/results/tsv_summaries/`, its model-size line plots in
`results/tests/layer_depth/depth_<D>/results/pictures/model_size_lineplots/`. A second rule,
`layer_depth_model_size`, gathers the model-size table of every depth and the last-layer rows of
the main one (the test's datasets, language models) into
`results/tests/layer_depth/model_size_within_family_spearman.tsv`, with a `relative_depth` column
(1 for the last layer). No main result is touched. The last
layer (depth 1) is not run: its embeddings, and every value of its four summary tables, are
identical to the main pipeline's (checked for the 21 BLOOMZ and Gemma models, quantised Gemma
models included), so the final-layer comparison uses the main `results/tsv_summaries/`.
Intermediate depths of the quantised models have run without errors but
have not been checked further.

**Rerunning.** A depth job runs only when one of its five summary tables is missing. After a
code or settings change, add `--forceall`: every depth job then starts its inner run, which
recomputes what Snakemake sees as outdated ([running guide](running_and_troubleshooting.md),
section 2). This includes every embedding of every depth (about 5 h 30 min): the embeddings of
the 21 BLOOMZ and Gemma models were computed before the `get_embeddings` rule received its depth
flag as a parameter, so their Snakemake records differ from the current rule. Edits to a script
that Snakemake does not see, such as `get_embeddings.py`, are not picked up that way: first delete
the outputs of the first affected rule in each depth directory, for example
`results/tests/layer_depth/depth_*/results/language_models/*/embeddings/*.parquet` after a change
to `get_embeddings.py`, which recomputes every embedding and everything downstream. Copy
`results/tests/layer_depth/depth_<D>/results/tsv_summaries/` elsewhere first to keep the previous
numbers.

**Model size only.** Build the main pipeline's model-size table (last layer), then run this
test, which rebuilds each depth's model-size table and the combined table where they are
outdated:

```bash
snakemake results/tsv_summaries/model_size_within_family_spearman.tsv --use-conda --cores 4
snakemake -s workflow/additional_tests/layer_depth/Snakefile --use-conda --cores 4 --resources gpu=1
```

To recompute them even if up to date, add `--forcerun plot_alignment_enrichment_model_size` to
the first command and, before the second, delete each depth's table,
`results/tests/layer_depth/depth_*/results/tsv_summaries/model_size_within_family_spearman.tsv`, so
that each inner run rebuilds it.

## 2. Narratives dependency test

Tests whether the whole-cortex Spearman RSA of the language models on Narratives survives the
dependencies between the 18 tasks (shared story, speaker or source). Method and results:
[`statistics.md`](../reference/statistics.md), section 8, "Dependencies between the Narratives
tasks". The tables, settings and code call the tasks *units* (`unit`, `units`,
`unit_blocks`). The checks on the two Shapes tasks are a separate test (section 7).

**Running it.**

```bash
snakemake -s workflow/additional_tests/narratives_dependencies/Snakefile --use-conda --cores <N>
```

**Settings.** `config/narratives_dependencies.yaml` lists the four blocks of related tasks
(`unit_blocks`) and the five unrelated tasks (`unrelated_units`); together they must name every
task once. The Shapes checks (section 7) read the same file. The relabellings and the seed are the
main config's `number_of_relabellings` and `random_seed`, so the tests reuse the pipeline's
permutation stream.

**What it does.** One rule, `narratives_dependencies`. It rebuilds the brain and model similarity
matrices as the Spearman RSA rule does (capped model embeddings) and first checks every full RSA
coefficient against `results/tsv_summaries/all_spearman_alignment_scores.tsv`, stopping if one
differs by more than 10⁻⁵. Then it computes the restricted permutations (240 per pairing of the two
2-task blocks), the leave-out RSA (without each task, each block and both 2-task blocks; one task
per block; without the pairs inside a block) and the mean similarity rank of each task. Runs in a
few minutes on the frontend.

**Outputs**, in `results/tests/narratives_dependencies/`:

- `model_level_restricted_permutations.tsv`: one row per pairing, similarity type and model: the
  coefficient, the published and restricted p-values, the restricted q-value, the null means and
  the counts at least as large among the unswapped and swapped permutations;
- `model_level_leave_out.tsv`: one row per check, similarity type and model: `units` (number of tasks), pairs, ρ, p and
  q (BH across the models of a check, similarity type and, for the `one unit per block` check, subset).
  For that check, `subset` names the chosen task of each block (the five unrelated tasks are always
  kept); the check without the pairs inside a block has no test, so its p and q are empty;
- `summary_leave_out.tsv`: one row per check and similarity type: `units`, pairs, median, minimum and
  maximum ρ over the models, tests, and tests with p < 0.05 and q < 0.05 (for the `one unit per block`
  check, over every model and subset);
- `unit_distinctness.tsv`: one row per task: the mean rank of its similarities to the other tasks,
  in the brain and in the median model ranks, per similarity type.

**Rerunning.** Add `--forceall` to the command above.

## 3. Duration and length test

Tests whether story duration or length explains the whole-cortex Spearman RSA of the language models
on Narratives and Nature Stories. Method and results: [`statistics.md`](../reference/statistics.md),
section 8, "Duration and length". The same script also runs on Narratives without the two Shapes
tasks, in the Shapes checks (section 7).

**Running it.**

```bash
snakemake -s workflow/additional_tests/duration_length_controls/Snakefile --use-conda --cores <N>
```

**Settings.** `config/duration_length_controls.yaml` lists the datasets with the repetition time
of their scans (`repetition_times`: Narratives 1.5 s, Nature Stories 2.0 s), which turns a scan
length in volumes into minutes, and `repetition_time_exceptions`, the tasks scanned with another
TR than their dataset (now `milkywaysynonyms`, 1.52 s, the `RepetitionTime` of its BOLD
sidecars). Relabellings and seed come from the main config.

**What it does.** One rule, `duration_length_controls`. For each dataset it reads each story's
shortest scan from the parcel time series listed in `results/mind/<dataset>/manifests/isc_manifest.tsv`,
checks every published RSA coefficient as the dependency test does, and computes the partial RSA
controlling for duration and for each model's token count, the association of duration with the
brain and model geometries, and the association of mean ISC with duration, tokens and (Narratives)
the number of subjects. The script's optional `--excluded_units` leaves tasks out of every dataset;
then the geometries, ranks and permutations are recomputed on the remaining tasks, and no published
coefficient is checked. Runs in about 2 min.

**Outputs**, in `results/tests/duration_length_controls/`:

- `stimuli.tsv`: one row per story: scan length in volumes and minutes, subjects, mean ISC, mean
  token count over the models;
- `model_level_partial_rsa.tsv`: one row per dataset, similarity type and model: plain,
  duration-model, and partial (duration, tokens) coefficients with p- and q-values (BH across the
  models of a dataset and similarity type), and the published p- and q-values of the plain
  coefficient (`published_p`, `published_q`; absent when tasks are left out);
- `brain_duration.tsv`: the association of duration with the brain geometry, per dataset and
  similarity type;
- `mean_isc_associations.tsv`: the two-sided permutation tests of mean ISC against each property,
  per dataset.

**Rerunning.** Add `--forceall` to the command above.

## 4. Similarity-type test

Tests why local alignment on Narratives (*k* = 5) is significant for almost every language model
under Spearman similarity but for few under cosine or Pearson. Method and results:
[`statistics.md`](../reference/statistics.md), section 8, "Why the similarity types differ on
Narratives".

**Running it.**

```bash
snakemake -s workflow/additional_tests/similarity_type_check/Snakefile --use-conda --cores <N>
```

**Settings.** `config/similarity_type_check.yaml`: the number of subsampling draws
(`subsample_draws`, 20), the number of highest-ISC parcels left out (`top_parcels`, 17) and the
offset of the log transform (`log_offset`, 0.05). The subsample size is not a setting: it is the
smallest story's number of subjects (14). *k* is the Narratives `number_of_neighbours` of the main
config.

**What it does.** One rule, `similarity_type_check`. It recomputes the brain neighbours and the
model-level alignment of every language model under four conditions (published ISC, every story
subsampled to the same number of subjects, without the highest-ISC parcels, log ISC) and tests them
with the pipeline's relabelling null. Two checks stop it if they fail: the published condition must
reproduce the pipeline's alignment and p-values
(`results/tsv_summaries/all_model_brain_alignment_scores.tsv`), and the ISC recomputed from the
parcel time series must match the published ISC. Runs in about 1 min 30 s.

**Outputs**, in `results/tests/similarity_type_check/`:

- `model_level_alignment.tsv`: one row per condition, draw, similarity type and model: the observed
  alignment, p and q (BH across the models of a condition, draw and similarity type);
- `summary_alignment.tsv`: one row per condition and similarity type: the median observed alignment
  and the number of models with p < 0.05 and q < 0.05 (median, minimum and maximum over the
  draws);
- `isc_properties.tsv`: the median skewness of the ISC vectors before and after the log transform,
  the variance share of the highest-ISC parcels and their label IDs (1-based Schaefer IDs), the
  number of ISC values at most 0 and the smallest value, and the subsample size.

**Rerunning.** Add `--forceall` to the command above.

## 5. Image overlap test

Counts the COCO images shared by the retained NSD and Caption Scene stimuli. Results:
[`fmri_preprocessing.md`](../reference/fmri_preprocessing.md), "Overlap between the Caption Scene
and NSD images".

**Running it.**

```bash
snakemake -s workflow/additional_tests/image_overlap/Snakefile --use-conda --cores <N>
```

**Settings.** None of its own: it reads `nsddata/experiments/nsd/nsd_stim_info_merged.csv` under
the NSD `dataset_dir` and `Stimulus_index.tsv` next to the Caption Scene image folder, both from
the main config.

**What it does.** One rule, `image_overlap`, which matches the retained images of each dataset (the
concepts of `results/mind/{nsd_data,caption_scene}/isc_dataframe.parquet`) by COCO image ID, and
also compares the full stimulus sets. Runs in a few seconds.

**Outputs.** `results/tests/image_overlap/image_overlap.tsv`: one row per count (retained images,
images retained in both datasets and their COCO IDs, full-set overlaps).

**Rerunning.** Add `--forceall` to the command above.

## 6. Regional crossover test

A collaborator's analysis, reproduced as closely as possible: on Caption Scene, vision and language
models in the visual and language regions; on Narratives, Nature Stories and NSD (the datasets with
one stimulus type), the models of that type in its region and in the whole cortex. Method and
results:
[`regional_crossover.md`](../reference/regional_crossover.md).

**Running it.**

```bash
snakemake -s workflow/additional_tests/regional_crossover/Snakefile --use-conda --cores <N>
```

**Settings.** `config/regional_crossover.yaml`: the similarity type (`similarity_type`, Spearman
only) and the concept bootstrap of every dataset (`bootstrap_iterations` 2000, `bootstrap_seed` 73,
`bootstrap_percentiles` 2.5 and 97.5). The stored neighbour files are cut to every *k* configured
for the dataset (`number_of_neighbours` in `config/config.yaml`), one job per dataset and *k*.

**What it does.** Two rules (target rule `all_regional_crossover`):
`regional_crossover_caption_scene` follows the collaborator's Caption Scene script, and
`regional_crossover_region_vs_whole_cortex` generalises their Narratives script to every dataset
whose `stimuli_dir` in `config/config.yaml` has a single stimulus type.
Both follow the scripts step by step except for the bootstrap settings, which are shared, so the
bootstrap intervals differ slightly from the collaborator's. Runs in about 1 min.

**Outputs**, in `results/tests/regional_crossover/`:

- `regional_crossover_caption_scene_{k}NN.tsv`: the cells A–D and the contrasts A − C and
  (A + D) − (B + C) with their 95% bootstrap intervals;
- `regional_crossover_caption_scene_families_{k}NN.tsv`: median, minimum, maximum and number of models
  of each family in cells A and C;
- `regional_crossover_{narratives,nature_stories,nsd_data}_{k}NN.tsv`: the region, the whole cortex and
  their difference with its 95% bootstrap interval, and the numbers of concepts and models.

**Rerunning.** Add `--forceall` to the command above.

## 7. Shapes checks

Seven checks on the two Shapes tasks of Narratives (`shapesphysical`, `shapessocial`), which the
whole-cortex RSA depends on: how far they sit from every other task in the brain and in each
language model, whether the duration and length controls hold without them, whether the
nearest-neighbour alignment survives without them, and four checks of what else sets them apart:
the time window of the ISC and the ISC on the story window alone, the subjects and who saw the
animation first, a table of the 18 tasks with their acquisition, and the ISC profile across the
cortex. The last four reproduce a collaborator's one-off scripts with the project's code. Method
and results: [`statistics.md`](../reference/statistics.md), section 8, "Dependencies between the
Narratives tasks" (with "What else sets the Shapes tasks apart") and "Duration and length".

**Running it.**

```bash
snakemake -s workflow/additional_tests/shapes_checks/Snakefile --use-conda --cores <N>
```

**Settings.** The Shapes tasks are the block named `shapes` in
`config/narratives_dependencies.yaml`, and the order of the tasks in the similarity tables and
plots is the order of its blocks followed by its unrelated tasks; the tables of the four newer
checks list the tasks in alphabetical order. The repetition times of Narratives
(`repetition_times`, `repetition_time_exceptions`) come from
`config/duration_length_controls.yaml`; *k* is the main config's `narratives: number_of_neighbours`
(5); relabellings and seed come from the main config. `config/shapes_checks.yaml` holds what the
release does not, copied from Nastase et al. (2021): the length of the Shapes introduction and of
its silences (used only in a note), the scanning site, the three scanner protocols (a label and
the scanner model the sidecars must report), the protocol and acquisition period of every task,
and `release_tasks`, the release's name of the three Milky Way versions (`milkyway`). The release
files are the `narratives:` keys `event_meta`, `participants_table` and `bold_sidecar_pattern` of
the main config.

**What it does.** Nine rules (target rule `all_shapes_checks`, the default):

- `shapes_similarity_ranks` rebuilds the brain and model similarity matrices as the Spearman RSA
  rule does and ranks every pair of tasks among the 153 pairs of its source (the brain or a
  language model) and similarity type; `plot_shapes_similarity` (visualisation environment, one
  job per similarity type) draws them;
- `shapes_duration_length_controls` runs the script of the duration and length test (section 3)
  on Narratives with the Shapes tasks left out;
- `shapes_nearest_neighbours` runs the model-level nearest-neighbour test on all tasks, stops if
  its p-values differ from `results/tsv_summaries/all_model_brain_alignment_scores.tsv` by more
  than 10⁻⁵, and repeats it without the Shapes tasks, with brain and model neighbours recomputed
  among the remaining 16; `plot_nearest_neighbour_enrichment` (visualisation environment, one job
  per similarity type) draws both;
- `shapes_story_window_isc` recomputes the ISC of every task on its story window alone: each scan
  cut to the story onset and duration of `event_meta.json`, as the release's own ISC code does;
- `shapes_scans` writes the time window, participants and task tables. It first reads the BOLD
  sidecar of every scan and stops if a task's scans differ in scanner, coil, sequence, echo time
  or TR, if a task's scanner or TR is not that of the config, or if the protocols of the config
  cannot be told apart in the sidecars;
- `shapes_isc_profile` (one job per window, `whole_scan` or `story_window`) compares each Shapes
  task's ISC, parcel by parcel, with the mean and SD of the 16 other tasks, per task and per Yeo
  network; `plot_shapes_isc_profile` (visualisation environment) draws it.

Takes about 2 min on one core of the frontend (2026-12-14), of which about 15 s for the four
newer rules (2026-12-15).

Every figure of this test is saved as PNG and, with the same name, as vector PDF, at its printed
size (see [`statistics.md`](../reference/statistics.md), section 7).

**Outputs**, in `results/tests/shapes_checks/`, one folder per check:

- `similarity/similarity_ranks.tsv`: one row per similarity type, source (`brain` or a model) and
  ordered pair of different tasks (`task`, `other_task`; each pair appears in both orders):
  `percentile_rank`, the rank of the pair among all 153 pairs of that source (tied pairs share the
  mean of their positions), rescaled from 1–153 to 0–100 (0 the least similar pair; why among all
  pairs, in [`statistics.md`](../reference/statistics.md), section 8);
- `similarity/similarity_heatmap_<similarity_type>.png`: one figure per similarity type, with an
  18 × 18 heatmap of `percentile_rank` for the brain and for each language model (in family and
  size order), the tasks in the order of the settings, the diagonal grey and the Shapes rows and
  columns framed by white lines;
- `similarity/shapes_similarity_lineplot_<similarity_type>.png`: one figure per similarity type,
  with a panel per Shapes task: the 16 other tasks on the x-axis, `percentile_rank` on the y-axis,
  one line per model (one Okabe-Ito colour per family, lighter for smaller models), the brain in
  thick black, and two reference lines: for each other task, the mean of its ranks with the 15
  other non-Shapes tasks, in the brain (dotted black) and averaged over the models (dashed grey).
  The lines only help reading: the tasks have no order;
- `duration_length_controls/`: the four tables of the duration and length test (section 3) for
  Narratives without the Shapes tasks (16 tasks);
- `nearest_neighbours/model_level_nearest_neighbours.tsv`: one row per check (`without none`: all
  tasks; `without shapes`), similarity type and model: `units` (number of tasks), alignment, null
  mean alignment, enrichment (alignment over its null mean, as in the main pipeline), p and q (BH
  across the models of a check and similarity type);
- `nearest_neighbours/summary_nearest_neighbours.tsv`: one row per check and similarity type:
  `units`, median, minimum and maximum alignment, null mean and enrichment over the models, tests,
  and tests with p < 0.05 and q < 0.05;
- `nearest_neighbours/nearest_neighbour_enrichment_lineplot_<similarity_type>.png`: one figure per
  similarity type, laid out like the main pipeline's enrichment line plot (models in family and
  size order, enrichment = 1 dashed) but without error bars: the enrichment on all 18 tasks (open
  circles) and without the Shapes tasks (filled circles), an arrow per model from the first to the
  second labelled in red with the change in enrichment (e.g. −0.09), and the p- and q-value
  asterisks of the test without Shapes. The y-axis is linear and fitted to the values, not the main
  plot's symlog axis from 0, so that the drops stay visible;
- `story_window/story_window.tsv`: one row per task: scan volumes, story onset, end and length in
  volumes, and the mean ISC over the 200 parcels on the whole scan and on the story window; and
  `story_window/task-<task>_story_isc.npy`, the story-window ISC vectors;
- `time_window/p1_temporal_windows.tsv`: one row per task: subjects, scans, repeated scans
  averaged, TR, the volumes used by the ISC (the shortest scan), the longest and median scan and
  how many volumes are cut at the end, the duration used and the longest, in seconds, the story
  onset and duration of `event_meta.json`, and a note;
- `participants/`: `p2_subject_overlap_counts_18x18.tsv` and `p2_subject_overlap_jaccard_18x18.tsv`,
  the subjects shared by every pair of tasks (count and Jaccard index);
  `p2_shapes_subject_overlap_summary.tsv`, per task its subjects and their overlap with each Shapes
  task; `p2_shapes_overlap_details.json`, the Shapes subjects in both tasks, in one only and in
  other tasks; `shapes_prior_viewing.tsv`, per Shapes task the subjects who watched the animation
  before and after hearing the story (`participants.tsv`);
- `task_table/p3_stories_summary_table.tsv`: one row per task: volumes and duration used, subjects,
  mean ISC over the 200 parcels, site, protocol and acquisition period;
- `isc_profile/<window>/` (`whole_scan`, `story_window`): `parcel_isc_profile_shapes_vs_other16.tsv`
  (per parcel: the ISC of each Shapes task, the mean, SD, median and range of the 16 others, the
  differences, *z* and the rank among the 18 tasks), `network_summary_shapes_vs_other16.tsv` (per
  Yeo network: means, mean *z* and parcels with |*z*| > 2), `story_spatial_profile_comparison_18.tsv`
  (per task: correlation across parcels with the mean of the others, and the same differences
  against the 16 non-Shapes tasks), `isc_profile_summary.json` (the same comparisons in summary,
  with the range among the 16 non-Shapes tasks), and two figures,
  `isc_profile_shapes_vs_other16.png` (the profiles with their difference and *z*) and
  `isc_scatter_and_story_correlations.png` (parcel ISC of each Shapes task against the mean of
  the others, and every task's correlation with the others).

**Rerunning.** Add `--forceall` to the command above.

## 8. Related-tasks neighbour test

Whether the nearest-neighbour alignment of Narratives comes from related tasks (same story,
speaker or production source) sitting among each other's neighbours in both the brain and the
models: the shared neighbours are split into pairs of tasks of the same block and the others, and
the model-level test is repeated with each task's own block excluded from its candidates. Method
and results: [`statistics.md`](../reference/statistics.md), section 8, "Nearest-neighbour
alignment with related tasks controlled".

**Running it.**

```bash
snakemake -s workflow/additional_tests/narratives_block_neighbours/Snakefile --use-conda --cores 1
```

**Settings.** The blocks are `unit_blocks` in `config/narratives_dependencies.yaml` (the Shapes
tasks are its block `shapes`); *k* is the main config's `narratives: number_of_neighbours` (5);
similarity types, relabellings and seed come from the main config.

**What it does.** One rule, `narratives_block_neighbours` (target rule
`all_narratives_block_neighbours`, the default), runs `scripts/block_neighbours.py` on the
whole-cortex Narratives similarity matrices, on all 18 tasks and on the 16 without Shapes. It first
reproduces the model-level p-values of
`results/tsv_summaries/all_model_brain_alignment_scores.tsv` on all tasks and stops if they differ
by more than 10⁻⁵. Takes about 2 min on one core of the frontend (2026-12-14).

**Outputs**, in `results/tests/narratives_block_neighbours/`:

- `model_level_block_neighbours.tsv`: one row per task set (`all tasks`, `without shapes`), test
  (`all candidates`, `own block excluded`), pairs (`all`, `same block`, `other`; only `all` when
  the own block is excluded), similarity type and model: `number_of_tasks`, `shared` (neighbours
  shared by brain and model), `null_mean_shared`, `alignment`, `enrichment` (`shared` over its null
  mean), p and q (BH across the models of a task set, test, pairs and similarity type);
- `summary_block_neighbours.tsv`: one row per task set, test, pairs and similarity type: median,
  minimum and maximum of `shared`, null mean and enrichment over the models, tests, and tests with
  p < 0.05 and q < 0.05;
- `block_neighbours.tsv`: one row per task set, similarity type, source (`brain` or a model) and
  block (every unrelated task is a block of one): `tasks` in the block and
  `within_block_neighbours`, the neighbour slots of its tasks taken by tasks of the same block.

**Rerunning.** Add `--forceall` to the command above.

## 9. Untrained-models test

Whether the Caption Scene nearest-neighbour alignment needs trained weights: a few models are
embedded again with the same architecture, tokenizer or image processor, layer and pooling, but
with random weights, and the model-level test is run on them beside the same models with their
trained weights and beside simple stimulus properties (caption lengths, image pixels, luminance
and colours), in the whole cortex and in the visual and language regions. Method and results:
[`statistics.md`](../reference/statistics.md), section 8, "Models with random weights".

**Running it.** The embedding rule needs a GPU (run it on node5, as the main pipeline):

```bash
snakemake -s workflow/additional_tests/untrained_models/Snakefile --use-conda --cores 1
```

**Settings**, in `config/untrained_models.yaml`:

- `untrained_models`: the models (keys of the main config's `models`; now `bloom_3b`,
  `gemma2_2b`, `dinov2_s`, `i21k_s`);
- `random_initialisation_seeds`: one random model per seed (now `[0, 1, 2, 3, 4]`);
- `stimulus_controls`: the stimulus properties tested like a model, each with the stimulus type
  it describes (now `english_caption_characters`, `chinese_caption_characters`, `image_pixels`,
  `image_mean_luminance`, `image_colour_histogram`);
- `control_pixel_side` (16) and `control_histogram_bins` (8): the size of the low-resolution
  image and the bins per channel of the colour histogram.

The neighbourhood sizes are the main config's `caption_scene: number_of_neighbours` (5, 25, 125);
the regions are the main config's `atlas: regions`; chunk length, chunk overlap, pooling,
similarity types, relabellings and seed come from the main config.

**What it does.** Three rules (target rule `all_untrained_models`, the default):

- `untrained_embeddings` (embedding environment, one GPU job per model and seed) runs
  `get_embeddings.py` with `--random_initialisation_seed` on the Caption Scene stimuli of the
  model's modality (captions or images);
- `stimulus_controls` (embedding environment, CPU, about 30 s) runs `scripts/stimulus_features.py`:
  one vector per concept for each control, in the format of the embedding files. The English
  caption length is counted on the captions the language models read, the Chinese one on the
  captions the participants read (`chinese_caption` of the caption table);
- `untrained_models_alignment` (numeric environment) runs `scripts/untrained_models.py`: the
  pipeline's model-level nearest-neighbour test for the trained and random embeddings of each
  model and for each control, under every similarity type, at every *k*, against the brain
  neighbours of the whole cortex (`results/mind/`), the visual region (`results/vision_mind/`) and
  the language region (`results/language_mind/`, language and auditory parcels). It stops if a
  trained model's p-value in the whole cortex, or in the region of its own stimulus type, differs
  from the published one (`results/tsv_summaries/all_model_brain_alignment_scores.tsv` and its
  `_vision` and `_language` versions) by more than 10⁻⁵. The test step takes about 40 min on one
  core of the frontend (13 of its 29 runs took 17 min on 2026-12-17).

**Outputs**, in `results/tests/untrained_models/`:

- `embeddings/<model>_seed<seed>_embeddings.parquet`: the random-weight embeddings, in the format
  of the main pipeline's embedding files;
- `stimulus_controls/<control>_features.parquet`: the stimulus controls, in the same format;
- `model_level_untrained_models.tsv`: one row per region (`whole_cortex`, `vision`, `language`),
  similarity type, *k*, model or control, and weights (`trained`; `random` with its `seed`; or
  `control`): `alignment`, `null_mean_alignment`, `enrichment` (alignment over its null mean, as in
  the main pipeline), p and q. The q-value of a trained model in the whole cortex is the published
  one (BH across all models of the dataset, similarity type and *k*); every other q-value is BH
  across the rows of the same kind (the trained models, the random models of one seed, or the
  controls) in the same region, similarity type and *k*.

**Rerunning.** Add `--forceall` to the command above; to recompute only the test, without the
embeddings, add `--forcerun untrained_models_alignment`.

## 10. Model-dependence test

How dependent the tests of one Benjamini-Hochberg family are, and what one test per family says.
Within a family every model is tested against the same brain matrix on the same relabellings, and
the models resemble one another, so a count such as "14 of 24 models are significant" does not
measure the amount of evidence. Method and results:
[`statistics.md`](../reference/statistics.md), section 8, "Dependence between the models of a
family".

**Running it.**

```bash
snakemake -s workflow/additional_tests/model_dependence/Snakefile --use-conda --cores <N>
```

**Settings.** None of its own. The test runs on the Spearman similarity only (`SIMILARITY_TYPE` in
its Snakefile). Datasets, models, *k*, relabellings and seed come from the main config; the Shapes
tasks are the block named `shapes` in `config/narratives_dependencies.yaml`; the depths, with
their datasets and models, come from `config/layer_depth.yaml`. It reads the outputs of the main
run and of the layer-depth test, so both must have run.

**What it does.** Two rules (target rule `all_model_dependence`, the default):

- `model_dependence` (one job per run and dataset, 12 in all: the four datasets of the main run,
  and Narratives and Nature Stories at each of the four depths) runs
  `scripts/model_dependence.py` on every family of its dataset: the nearest neighbours at each
  *k*, and the RSA. The Narratives job of the main run repeats its families without the Shapes
  tasks. For each family the script builds the table of null scores, relabellings × models: the
  nearest-neighbour nulls are read from the main workflow's
  `relabelled_common_neighbours` files; the RSA nulls, which the main workflow does not save, are
  recomputed from the embeddings with the pipeline's relabelling stream; without the Shapes tasks
  both are recomputed among the 16 remaining tasks. On all tasks it stops if the published
  results are not those of these nulls: a nearest-neighbour or RSA p-value differing by more
  than 10⁻⁵, or an RSA coefficient differing by more than 10⁻⁵;
- `gather_model_dependence` joins the jobs' tables into the three tables below.

The 12 jobs take about 7 min in all on one core, and about 3 min with `--cores 3`: nearly all
of it is the Caption Scene and NSD jobs (1000 stimuli each, under 3 min each; frontend,
2026-12-14).

**Outputs**, in `results/tests/model_dependence/` (the jobs' own tables are in
`parts/<run>/<dataset>/`). Every table starts with the columns that name a family:
`relative_depth` (1 for the final layer), `dataset`, `check` (`without none`: all stimuli;
`without shapes`), `measure` (`nearest_neighbours` or `rsa`) and `number_of_neighbours` (empty
for the RSA).

- `model_level_model_dependence.tsv`: one row per family and model, sorted by p-value within the
  family: `stimuli_type`, `model`, `score` (the mean alignment score, or the RSA coefficient),
  `null_mean_score` and `null_sd_score` (mean and SD of the score over the relabellings),
  `enrichment` (score over its null mean; nearest neighbours only), `p` (the published one; the
  recomputed one without Shapes) and `q` (BH across the models of the family);
- `summary_model_dependence.tsv`: one row per family: the median, minimum and maximum over the
  models of `score`, `enrichment` and `p`; `tests`, `tests_p05` and `tests_q05`;
  `tests_at_minimum_p`, the models whose p-value is the smallest possible, 1/(*N* + 1);
  `simes_p`; the two single tests, `median_score_null_mean`, `median_score_null_sd`,
  `median_score_p` and `mean_score`, `mean_score_null_mean`, `mean_score_null_sd`,
  `mean_score_p`; and, for each of `tests_p05` and `tests_q05`, the share of relabellings in
  which that number of significant models is 0 (`_null_none`), at least 1 (`_null_any`), at least
  the observed number (`_null_at_least_observed`) and every model (`_null_all`);
- `null_correlations.tsv`: one row per family and pair of stimulus types (`stimuli_types`, for
  example `language-vision`; `all`, every pair, when the family has both types): `pairs`, the
  number of pairs of models, and the median, minimum and maximum Pearson correlation between the
  null scores of two models over the relabellings.

**Rerunning.** Add `--forceall` to the command above.

## 11. Hemodynamic shift test

Whether the alignment of the two image datasets changes when every stimulus window starts later,
closer to the peak of the BOLD response. The main pipeline's NSD window covers 3 volumes (4 s)
starting 2 volumes after the onset; the Caption Scene
window covers 12 s from the caption onset, and ends before the response to the image has fully
developed. Why this matters: [`fmri_preprocessing.md`](../reference/fmri_preprocessing.md),
"Limitation: the hemodynamic delay".

**Running it.** On node5, as the main pipeline: each parcel extraction takes about as long as the
main pipeline's, or longer (see below):

```bash
snakemake -s workflow/additional_tests/hemodynamic_shift/Snakefile --use-conda --cores 4
```

The Snakefile reads the main pipeline's Caption Scene events manifest
(`results/mind/caption_scene/manifests/csd_events_manifest.tsv`) when it starts, so the main
pipeline must have run first.

**Settings**, in `config/hemodynamic_shift.yaml`: `shifts_volumes`, the shifts of each dataset
in volumes. Shifts are counted from the main
pipeline's window, and each list must include 0, that window itself. The two datasets use different
shifts, because their volumes have different lengths and the largest shift is limited by the
volumes left after the last window of each run:

| Dataset | Volume | Shifts | In seconds | Why the largest |
|---|---|---|---|---|
| NSD | 1.333 s | `[0, 1, 2, 3, 4]` | 0–5.3 s | every window ends at least 5 volumes before the end of its run (checked on 2026-12-15) |
| Caption Scene | 2 s | `[0, 1, 2]` | 0–4 s | shift 3 (6 s) was considered and left out: the last window of 708 of the 795 runs ends only 2 volumes before the end of the run, so 342 of the 1000 images would lose presentations at that shift (checked on 2026-12-16) |

The window lengths (3 volumes for NSD, 6 for Caption Scene), the models, the similarity types,
*k* (5, 25, 125), the parcels of the visual and language regions, the Caption Scene spline order
and `number_of_workers` come from the main config.

**What it does.** Target rule `all_hemodynamic_shift`, the default. For NSD:

- `write_hemodynamic_shift_parcel_manifest` copies the main pipeline's
  `results/mind/nsd_data/manifests/parcel_extraction_manifest.tsv`, with each window lengthened by
  the largest shift (from 3 to 7 volumes) and the parcel files moved to this test's folder.
- `extract_hemodynamic_shift_parcels` runs the main pipeline's `assemble_nsd_bold.py`, unchanged,
  in its NSD environment (the same environment file, so no new environment is built). It maps 7
  volumes per presentation instead of 3: it took 21.3 h on node5 (2026-12-15), against the main
  pipeline's 11.4–18.6 h. The first 3 volumes of each window are the main pipeline's values, bit
  for bit (checked on 3 presentations, 2026-12-15).

For Caption Scene:

- `write_caption_scene_hemodynamic_shift_manifests` copies the main pipeline's
  `csd_events_manifest.tsv`, with each window lengthened by the largest shift (from 6 to 8
  volumes), and writes it whole, with the path of each parcel file and the repetition of each
  image per subject, and as one manifest per run.
- `extract_caption_scene_hemodynamic_shift_run_parcels` runs the main pipeline's
  `extract_caption_scene_parcels.py`, unchanged, in its Caption Scene environment, once per run
  (795 jobs), with the main pipeline's registration to MNI. One run takes about 3 min on the
  frontend, about 13 h in all with 4 cores (an estimate). The first 6 volumes of each window are
  the main pipeline's values, bit for bit (checked on the 20 windows of one run, 2026-12-16).
  `extract_caption_scene_hemodynamic_shift_parcels` waits for all the runs.

For each dataset and stimulus type (NSD: vision; Caption Scene: vision and language),
`hemodynamic_shift` (numeric environment) runs `scripts/hemodynamic_shift.py`. For each shift it
takes the window starting that many volumes after the onset and computes the ISC, the brain
nearest neighbours and the alignment of every model of that stimulus type as the main pipeline
does, on the whole cortex and on the region of the stimulus type (visual or language). It compares
them with the main pipeline's model nearest-neighbour files. It stops if the shift-0 alignment
differs from `observed_average_alignment_score` in
`results/tsv_summaries/all_model_brain_alignment_scores.tsv` (or `_vision.tsv`, `_language.tsv`)
by more than 10⁻⁶. One NSD shift takes about 5 min on the frontend.

**Outputs**, in `results/tests/hemodynamic_shift/`:

- `parcel_extraction_manifest.tsv` and `parcels/`, the 21,118 NSD parcel series of the longer
  windows (about 120 MB); `caption_scene/` holds the same for the 15,900 Caption Scene windows,
  with `manifest_by_run/` and `parcel_flags/`;
- `<dataset>_<stimuli type>_model_level_hemodynamic_shift.tsv` (`nsd_data_vision`,
  `caption_scene_vision`, `caption_scene_language`): one row per `brain_region` (`whole_cortex`
  and `vision` or `language`), `similarity_type`, `number_of_neighbours` and `model`, with one
  column per shift, `alignment_shift_0`, `alignment_shift_1`, …: the mean alignment score over the
  concepts, as the pipeline's `observed_average_alignment_score`;
- `<dataset>_<stimuli type>_summary_hemodynamic_shift.tsv`: one row per brain region, similarity
  type, *k* and `shift_volumes`: the median, minimum and maximum alignment over the models,
  `models`, and `models_above_shift_0`, the models whose alignment is higher than with the main
  pipeline's window.

The test computes no p-values. The alignment expected by chance depends only on *k* and the
number of concepts, so it is the same at every shift.

**Rerunning.** `--forceall` also repeats both parcel extractions. To recompute only the
alignment, add `--forcerun hemodynamic_shift` instead.

**The NSD tables count from the onset.** The NSD outputs in this folder were computed when the main
window started at the image onset: their shift 0 is the window at the onset, and their shift 2 is the
present main window. A rerun would count from the present window instead (shifts 0–4 would start
2.7–8.0 s after the onset), and would overwrite these outputs after a full new extraction. To keep
the comparison with the window at the onset, do not rerun the NSD part, or copy the tables first.

## Leftover outputs from older versions

Older versions of three tests wrote tables under other names; a rerun writes the new names and
leaves the old files in place, out of date. They can be deleted:

- `results/tests/narratives_dependencies/`: `restricted_permutations.tsv`, `leave_out.tsv` and
  `leave_out_nearest_neighbours.tsv` (now `model_level_restricted_permutations.tsv` and
  `summary_leave_out.tsv`, and the Shapes checks' nearest-neighbour tables);
- `results/tests/narratives_dependencies/`: `model_level_leave_out_nearest_neighbours.tsv`,
  `summary_leave_out_nearest_neighbours.tsv`, `shapes_similarity_ranks.tsv` and `pictures/` (now
  in `results/tests/shapes_checks/`);
- `results/tests/duration_length_controls/models.tsv` (now `model_level_partial_rsa.tsv`);
- `results/tests/similarity_type_check/summary.tsv` (now `summary_alignment.tsv`).

## Changes

### 2026-11-25 17:30 — guide created

Created to hold, for every test outside the main pipeline, how to run it, its settings, what it
does, its outputs and how to rerun it. The layer-depth pilot section moved here from the running
guide, with the pilot's Snakefile now at `workflow/additional_tests/layer_depth_pilot/`; its
content is otherwise unchanged.

### 2026-11-26 12:00 — five tests added

Added the Narratives dependency checks, the duration and length controls, the similarity-type
check, the image overlap and the regional crossover, which used to be one-off scripts outside the
repository, with one section each; the introduction gains the table of every test, the command
that runs them all and how they are rerun.

### 2026-11-26 16:40 — pilot runs four depths

Section 1: the pilot no longer runs the last layer (depth 1), whose results were identical to the
main ones for its 21 models; the depths, the run time (about 5 h instead of 6 h 30 min) and the
final-layer comparison, now taken from the main results, are updated, as is the run time quoted
in the introduction.

### 2026-11-27 11:45 — OpenLLaMA in the pilot

Section 1: the pilot covers the three OpenLLaMA models too (24 models, 1540 jobs per depth, about
5 h 30 min in all). A new paragraph explains why a forced rerun recomputes every embedding and how
to add models with `--rerun-triggers mtime input` instead, as was done for OpenLLaMA.

### 2026-11-27 13:40 — every additional test called a test

The layer-depth pilot is now called the layer-depth test, and the other tests are named the same way: Narratives dependency test, duration and length test, similarity-type test, image overlap test and regional crossover test (table, section headings and introduction). File, rule and directory names are unchanged (`layer_depth_pilot`, `narratives_dependencies`, …).

### 2026-11-27 15:25 — layer-depth file and directory names without "pilot"

The test's Snakefile is now `workflow/additional_tests/layer_depth/Snakefile`, its settings
`config/layer_depth.yaml`, its rule `run_layer_depth` and its outputs
`results/tests/layer_depth_<D>/`; every path, command and rule name above follows.

### 2026-11-30 10:10 — regional crossover test on every dataset

Section 6: the region-vs-whole-cortex comparison runs on Narratives, Nature Stories and NSD, in one
rule, `regional_crossover_region_vs_whole_cortex`, which replaces `regional_crossover_narratives`
(its output file name is unchanged). The bootstrap uses one setting for every dataset, 2000
iterations and seed 73, instead of the collaborator's per-dataset values.

### 2026-11-30 10:40 — model-size analysis at every depth

Section 1: each depth's inner run also runs the model-size rule, and the new rule
`layer_depth_model_size` gathers the model-size tables of every depth and of the last layer into
one table. The recipe for adding models without recomputing the others asks for the model-size
table too and then builds the combined table.

### 2026-11-30 11:10 — one way to run every test

Every test was run the same way, with a forced rerun in place of the per-test `--forcerun` rule
names. The recipe for adding models with `--rerun-triggers mtime input` is removed: a rerun of the
layer-depth test now recomputes whatever Snakemake sees as outdated, and the section says what
that includes. A wrong claim that the main run ends with the layer-depth test is removed.

### 2026-12-10 15:15 — Narratives dependency test: nearest-neighbour alignment without Shapes

Section 2: the test also runs the model-level nearest-neighbour test without the two Shapes units,
after checking it against the published p-values on all units, and writes
`leave_out_nearest_neighbours.tsv`. Its run time rises from about 8 to about 10 min.

### 2026-12-10 15:49 — model-level and summary tables

The test outputs follow one naming rule, described in the introduction: `model_level_<name>.tsv`
for one row per model, `summary_<name>.tsv` for its summary over the models. The Narratives
dependency test now saves the leave-out RSA and the nearest-neighbour check per model, with p- and
q-values, next to their summaries; the similarity-type test saves its alignment per model and
draw. `restricted_permutations.tsv`, `models.tsv` and `summary.tsv` are renamed; the old names are
listed under "Leftover outputs from older versions". The dependency test's run time is given as a
range, after a run of 2.5 min.

### 2026-12-10 16:00 — commands written as Snakemake commands

Every command is now a plain Snakemake command on the test's Snakefile, with `--forceall` for a
forced rerun. The model-size analysis is run as two commands, with the files to delete before a
forced rerun.

### 2026-12-10 17:10 — layer-depth results in one folder

The test now writes everything to one folder, `results/tests/layer_depth/`: each depth to
`depth_<D>/` (was `results/tests/layer_depth_<D>/`) and the combined model-size table to
`model_size_within_family_spearman.tsv` (was `results/tests/layer_depth_model_size_within_family_spearman.tsv`,
the only file directly in `results/tests/`). Every path above follows.

### 2026-12-11 10:30 — Shapes checks: enrichment and duration control without Shapes

Section 2: the nearest-neighbour tables of the Narratives dependency test give the enrichment of
each model, so the local result without Shapes can be read on the same scale as the main
pipeline's. Section 3: the duration and length test also runs without the Shapes units on
Narratives, and its three model and association tables gain a `check` column; it reads the Shapes
units from `config/narratives_dependencies.yaml`. Both follow a supervisor's request to repeat
these checks without the Shapes units.

### 2026-12-11 11:30 — Shapes similarity ranks and figures

Section 2: the Narratives dependency test also writes `shapes_similarity_ranks.tsv` and draws, per
similarity type, a heatmap and a line plot of how the two Shapes units rank against every other
unit in the brain and in each language model, with reference lines for a typical unit. It now has
a target rule and a second rule in the visualisation environment; the plain command builds both.
This answers a supervisor's request to see whether the Shapes units are far from every other unit
alike, and whether both are or mainly the physical version.

### 2026-12-11 13:50 — Shapes figures: titles and labels

Section 2: the titles of the Shapes heatmap and line plot now follow the "<level> <quantity>"
pattern of the other plots (concept-level), the heatmap title says it is a heatmap, the value is
called a percentile rank (it is the rank rescaled to 0–100, not a rank), and the units are called
tasks, as in Narratives.

### 2026-12-11 13:55 — enrichment line plot with and without Shapes

The Narratives dependency test has a third rule, `plot_nearest_neighbour_enrichment`, which draws
one figure per similarity type with the nearest-neighbour enrichment of every language model on all
units and without the Shapes units, joined by an arrow per model. It reads the existing
model-level table, so the test itself does not rerun.

### 2026-12-11 14:00 — Narratives dependency pictures in their own directory

Section 2: the nine pictures of the Narratives dependency test moved from the test directory to
`pictures/`, in one subdirectory per kind of plot (Shapes heatmaps, Shapes line plots,
nearest-neighbour enrichment line plots), so that the tables and the pictures are kept apart.

### 2026-12-11 14:32 — change in enrichment written beside each arrow

The enrichment line plot with and without Shapes now writes each model's change in enrichment
(without Shapes minus all units, two decimals, in red) beside its arrow, so the size of the drop can be read
without the y-axis.

### 2026-12-11 15:00 — Narratives tasks

Sections 2 and 3: the Narratives stimuli are called tasks instead of units, column names stay in
backticks (`units`, `one unit per block`), and section 2 says that the tables, settings and code
call the tasks units. In section 3, "all units" becomes "all stimuli", since that check covers
Nature Stories too. The enrichment line plot's title and legend say tasks as well.

### 2026-12-14 15:30 — Shapes checks in their own test

The three checks on the Shapes tasks asked for by the supervisor (similarity of every pair of
tasks, duration and length controls without Shapes, nearest-neighbour test without Shapes) moved
out of the Narratives dependency test and the duration and length test into a new test, section 7,
with one output folder per check. The similarity check now also draws, per similarity type, the
18 × 18 similarity heatmaps of the brain and of every language model; its rank table covers every
pair of tasks, and the earlier heatmap of the Shapes rows only was removed. Sections 2 and 3 are
back to their own checks: the dependency test has a single rule and no pictures, and the duration
test has no `check` column. Old outputs of the moved checks are listed under "Leftover outputs from
older versions".

### 2026-12-14 16:05 — regional crossover at every neighbourhood size

Section on the regional crossover: the test now cuts the stored neighbour files to every *k* of the
dataset instead of reading them at the largest *k* only, so its outputs carry a `_{k}NN` suffix
(`regional_crossover_caption_scene_{k}NN.tsv`, `regional_crossover_caption_scene_families_{k}NN.tsv`,
`regional_crossover_{dataset}_{k}NN.tsv`). The settings and outputs paragraphs say so. The old
files without the suffix were identical to the new largest-*k* files and were deleted.

### 2026-12-14 16:30 — related-tasks neighbour test

New section 8 and table row: the test `narratives_block_neighbours`, which checks whether the
Narratives nearest-neighbour alignment comes from related tasks being near each other in both
spaces.

### 2026-12-14 17:00 — untrained-models test

New section 9 and table row: the test `untrained_models`, which runs the Caption Scene
nearest-neighbour test on models with random weights beside the same models trained.

### 2026-12-14 19:00 — model-dependence test

New section 10 and table row: the test `model_dependence`, which measures how dependent the tests
of one Benjamini-Hochberg family are and gives one test per family on the relabellings that all
models share.

### 2026-12-15 06:30 — ties in the RSA test

Section 10: the model-dependence test now requires the published RSA p-values to equal those of
its recomputed nulls, instead of accepting a range, since the pipeline now counts relabelled
coefficients equal to the observed one (`docs/reference/statistics.md`, section 6). The tests
`narratives_dependencies` and `model_dependence` count them with the same constant; both were
rerun, with `duration_length_controls` and `shapes_checks`, which read the RSA summary table.
Changed outputs: p- and q-values of `narratives_dependencies/model_level_leave_out.tsv` (1434 of
6984 p-values, by at most 0.0009; `summary_leave_out.tsv` is unchanged), the published p- and
q-values of Nature Stories in `duration_length_controls/model_level_partial_rsa.tsv` (19 each),
and the Nature Stories RSA p- and q-values of the `model_dependence` tables (27 and 31 rows).
The `shapes_checks` tables are unchanged.

### 2026-12-15 06:40 — ties in the duration and length test

Section 3: `duration_length_controls.py` counts relabelled coefficients equal to the observed
one with the shared constant in all its tests. Both runs of the script were repeated (the test
itself and `shapes_duration_length_controls` of the Shapes checks): in
`model_level_partial_rsa.tsv`, 31 of 144 `model_duration_p` values rose by at most 0.0003 (5 of
72, by 0.0001, without the Shapes tasks), with the q-values that follow from them; the other
columns and the other three tables are unchanged.

### 2026-12-15 14:25 — hemodynamic shift test

New section 11 and table row: the test `hemodynamic_shift`, which recomputes the NSD alignment with
the stimulus windows shifted by 1 to 4 volumes after the onset.

### 2026-12-15 15:10 — Shapes checks: time window, participants, task table, ISC profile

Section 7: the Shapes checks now have nine rules. Four new ones reproduce a collaborator's one-off
checks and extend them: the ISC on the story window alone, the time window and participants tables
(with who saw the animation first), the table of the 18 tasks checked against the BOLD sidecars,
and the ISC profile on the whole scan and on the story window. New settings file
`config/shapes_checks.yaml` and three new keys of the main config.

### 2026-12-15 15:15 — repetition-time exception

Section 3: the duration and length test reads `repetition_time_exceptions`, the tasks with
another TR than their dataset: the 17 `milkywaysynonyms` scans have a TR of 1.52 s.

### 2026-12-16 18:30 — hemodynamic shift test on Caption Scene

Section 11: the test now also covers Caption Scene, with its own per-run parcel extraction and
the language models next to the vision models. The settings give each dataset its own shifts
(NSD 0–4 volumes, Caption Scene 0–2), with the reason for the largest shift of each; the NSD
tables are renamed with the dataset and stimulus type, and the measured duration of the NSD
extraction replaces the estimate.

### 2026-12-16 21:00 — Shapes figures at their printed size

`shapes_checks`: every figure is drawn at its printed size, with 7-pt text, and saved as PDF as
well as PNG. In the line plot of the Shapes ranks the legend moved below the panels; in the
enrichment line plot the change of each model is written above its higher point, where it no
longer overlaps the neighbouring labels.

### 2026-12-17 10:30 — untrained-models test: more seeds, regions, stimulus controls

Section 9: the test now runs five random seeds per model, the visual and language regions besides
the whole cortex, and five stimulus controls (English and Chinese caption length, low-resolution
pixels, mean luminance, colour histogram) from the new rule `stimulus_controls`; the output table
has a `region` column and `control` rows, and the published check covers the regions.

### 2026-12-18 10:46 — hemodynamic shift test: new main NSD window

Section 11: the main NSD window now starts 2 volumes after the onset. The section says what the
shifts of the existing NSD tables refer to, and what a rerun would do.

### 2026-12-18 11:55 — Shapes figures with 5-pt text

`shapes_checks`: the text of the figures is 5 pt instead of 7 pt, as in the main pipeline.
