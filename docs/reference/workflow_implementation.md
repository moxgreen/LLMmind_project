# Workflow implementation: sub-projects, scripts and rules

> *Written with AI assistance (Claude Code). See [`docs/AI_USAGE.md`](../AI_USAGE.md).*

This page describes how the workflow is put together: the sub-project behind each analysis step,
its `Snakefile`, and every Python script, rule and shared library module it uses. It is the
script inventory of the project; what each step computes, and why, is on the pages it links to.
Conda environment definitions are not listed: they specify software, not analysis steps.

## 1. Top-level workflow

[`workflow/Snakefile`](../../workflow/Snakefile) reads the global configuration
[`config/config.yaml`](../../config/config.yaml), determines the valid combinations of datasets,
stimulus types, models, similarity types and numbers of nearest neighbours, and includes the
sub-projects below. A dataset–model combination is evaluated only when the model's modality
matches the dataset's stimulus type. Each sub-project has its own `Snakefile`, which defines its
rules and their input and output files.

## 2. Dataset processing

The four branches under `workflow/dataset_processing/` turn each dataset's fMRI data and stimulus
metadata into one ISC vector of 200 parcels per retained stimulus, saved as
`results/mind/<dataset>/isc/task-<stimulus>_isc_mean.npy`, and prepare the matching stimuli for
the models. Separate branches are needed because the datasets differ in file layout, design,
stimulus timing and data format. What the dataset authors did to the data before this workflow,
and what each branch does up to the ISC (windows, registration, atlases, repeat averaging,
retained stimuli), is in [`fmri_preprocessing.md`](fmri_preprocessing.md). The ISC itself
(leave-one-subject-out Pearson correlation computed from centred sums, arithmetic mean over
subjects without a Fisher z transform, an error instead of a fallback value for a constant time
course) is described there too, in section 2.

### 2.1 Caption Scene

[`workflow/dataset_processing/caption_scene_dataset/Snakefile`](../../workflow/dataset_processing/caption_scene_dataset/Snakefile)
matches run-level fMRI data with their events, registers each participant's anatomy to MNI,
samples each run at precomputed atlas coordinates, cuts event windows from the parcel time series,
computes the stimulus-level ISC, and writes the English captions used by the language models.

- **`make_caption_scene_manifest.py`** builds the event-level manifest from the BOLD runs and
  their run tables. Unreadable BOLD files, blank trials, non-matching caption–image trials and
  entries without an image are left out. Each event's window starts at its onset (plus the
  configured shift, 0) and lasts ceil(duration/TR) volumes. Stimuli seen by fewer than
  `minimum_subjects_per_stimulus` participants are dropped, and every image of the release that
  is not retained is written to the dataset's exclusion file. The script also writes one manifest
  per run.
- **Rule `fetch_mni_template`** downloads the MNI152NLin6Asym T1-weighted template from the
  TemplateFlow server with `curl`.
- **Rule `register_caption_scene_t1w`** registers each participant's T1-weighted image to that
  template with `antsRegistrationSyNQuick.sh` (rigid, affine and SyN), keeping the transforms used
  to sample the BOLD data, and then runs `plot_caption_scene_registration_qc.py`.
- **`plot_caption_scene_registration_qc.py`** draws the registered T1-weighted image with the
  template's edges on top, one quality-control plot per participant.
- **`compute_caption_scene_sampling_coordinates.py`** warps the native BOLD voxel indices and a
  field-of-view mask onto the grid of nilearn's Schaefer atlas with the participant's transforms,
  and keeps, for every atlas voxel inside a parcel, the native coordinate to sample when the
  warped mask reaches `inside_threshold` (0.999). It reports each parcel's coverage and stops if
  a parcel has no voxel inside the field of view. All runs of a participant must share one BOLD
  grid, so the coordinates serve every run.
- **`extract_caption_scene_parcels.py`** samples the volumes of each run that fall inside an event
  window at those coordinates, with spline interpolation of the configured order (3, cubic),
  averages the sampled voxels of each parcel in memory, and saves one parcel time series per
  event window.
- **`compute_caption_scene_isc.py`** groups the windows of each stimulus, averages repeated
  presentations within participant, and computes the leave-one-subject-out ISC.
- **`write_caption_scene_stimuli_transcripts.py`** writes one English text file per retained
  caption, from the translated caption table and the retained-stimulus manifest.

### 2.2 Narratives

[`workflow/dataset_processing/narratives_dataset/Snakefile`](../../workflow/dataset_processing/narratives_dataset/Snakefile)
finds the valid BOLD scans of each task, applies the configured scan and task exclusions, writes
the parcel and ISC manifests, renames the transcripts to the task identifiers, and produces one
ISC vector per retained task. Manifest construction, scan filtering, transcript renaming and the
list of excluded tasks are written directly in the `Snakefile`. The truncation of a task's runs
to the shortest one is done by the shared `compute_isc_from_files()` in
[`compute_isc.py`](../../workflow/libraries/compute_isc.py).

The configuration lists 28 task labels, while the release contains 27 spoken stories, because
some labels are variants of one story; labels and stories therefore do not map one to one. Which
labels are dropped, and which of the 18 retained tasks are related, is in
[`fmri_preprocessing.md`](fmri_preprocessing.md) (section 2) and
[`statistics.md`](statistics.md) (section 8, "Dependencies between the Narratives units").

- **`extract_narratives_parcels.py`** downloads the Schaefer atlas in MNI152NLin2009cAsym space
  from the TemplateFlow server (nilearn's copy is in MNI152NLin6Asym), resamples it to each BOLD
  grid with nearest-neighbour interpolation, and averages each retained scan within the parcels,
  giving one time-by-parcel array per scan.
- **`compute_narratives_isc.py`** groups the parcel time series by task and subject, truncates
  each task's runs to the shortest one through the shared ISC loader, averages repeated runs
  within subject, and computes the leave-one-subject-out ISC.

### 2.3 Nature Stories

[`workflow/dataset_processing/nature_stories_dataset/Snakefile`](../../workflow/dataset_processing/nature_stories_dataset/Snakefile)
splits the released response matrices back into stories, maps the native voxels to the
fsaverage surface, averages the surface data within the Schaefer parcels, computes the ISC, and
turns the OpenNeuro ds003020 TextGrid annotations into story transcripts. The corrected story
boundaries are described in [`fmri_preprocessing.md`](fmri_preprocessing.md) ("Corrected Nature
Stories story boundaries"); the transcripts and the check that both releases describe the same
stories, in [`nature_stories_stimuli.md`](nature_stories_stimuli.md).

- **`derive_nature_stories_run_onsets.py`** derives the corrected boundaries of the ten training
  stories in the concatenated `zRresp` matrix. Walking the stories in order, it searches within
  3 TRs of each boundary of the archive's `run_onsets.json` for the cut that leaves the story
  segment z-scored (voxelwise mean 0 and standard deviation 1 within 1e-10, voxels containing NaN
  left out), stops if none does, requires all participants to give the same boundaries, and
  writes `responses/new_run_onsets.json`, which the parcel-extraction step reads. The derivation is part of the workflow; the comparison of the corrected story
  lengths with the ds003020 lengths was a one-off check and is not rebuilt by any rule.
- **`extract_nature_stories_parcels.py`** maps each participant's responses from native voxels to
  the parcels: voxels with a non-finite value in `zRresp` or `zPresp` are removed, each
  fsaverage row of the sparse mapper is renormalised to its original total weight, and only the
  fsaverage vertices supported in every participant are averaged within each parcel. Each story
  is cut from its response matrix with the onset and length of the parcel manifest, without
  building the full vertex-by-time matrix, and a table of removed voxels per participant is
  written for quality control.
- **`compute_nature_stories_isc.py`** collects each story's parcel time series, requires exactly
  the expected number of participants without duplicates (a length mismatch stops the shared ISC
  loader), and computes the leave-one-subject-out ISC.
- **`convert_nature_stories_textgrids.py`** converts the word tier of each TextGrid into a
  lowercase, space-separated transcript, after removing empty and non-speech labels.
- **`check_nature_stories_textgrids.py`** rebuilds the released per-volume word-count,
  phoneme-count and semantic features from the TextGrids and compares them with the released
  feature matrices (the cross-release check).

### 2.4 NSD

[`workflow/dataset_processing/nsd_data_dataset/Snakefile`](../../workflow/dataset_processing/nsd_data_dataset/Snakefile)
matches the run-level design files with the `func1pt8mm` BOLD time series, indexes every image
presentation, keeps the images whose usable presentations span at least
`minimum_subjects_per_stimulus` participants, maps each event window to MNI, extracts the parcel
time series, averages repeated presentations within participant, computes the ISC, and exports
the images for the vision models.

- **`make_nsd_manifest.py`** matches design and BOLD files by session and run (a run may have at
  most one BOLD volume more than its design), takes every nonzero design entry as an image onset
  and its window as ceil(duration/TR) = 3 volumes, starting `onset_shift_volumes` (2) after the
  onset (a window beyond the run stops the script), keeps the stimuli shown to at least `minimum_subjects_per_stimulus` participants
  (default 2), lists the others in the dataset's exclusion file, and writes the occurrence,
  stimulus, run quality-control and metadata manifests.
- **`assemble_nsd_bold.py`** crops each presentation window and maps it on its own from
  `func1pt8` space to MNI with NSD's own transform and `nsdcode`'s `interp_wrapper`, as
  `NSDmapdata.fit()` does, with the interpolation set by `map_interpolation` (cubic); the
  transform is loaded once per participant. It then averages the mapped volumes within the
  volumetric Schaefer parcels in memory, without concatenating repetitions.
- **`compute_nsd_isc.py`** groups the presentation windows of each retained image, requires equal
  window lengths, averages repeated presentations within subject, computes the
  leave-one-subject-out ISC and saves it as a NumPy array.
- **`export_nsd_stimuli.py`** reads the retained images from the `imgBrick` dataset of
  `nsd_stimuli.hdf5`, using the zero-based index recorded in the manifest, and writes one RGB PNG
  per image for the vision models. Captions are not used for NSD.

## 3. Brain-space similarity and nearest neighbours

[`workflow/isc_nearest_neighbours/Snakefile`](../../workflow/isc_nearest_neighbours/Snakefile)
collects each dataset's ISC vectors into one table and finds the nearest neighbours of every
stimulus in brain space. Similarities are computed block by block and reduced at once to the
top-ranked neighbours, so no full stimulus-by-stimulus similarity matrix is stored; the
similarity types and the tie rule at the k-th neighbour are in [`statistics.md`](statistics.md),
section 1.

- **`create_isc_manifest.py`** lists the ISC file of every eligible stimulus, the interface
  between the dataset-specific and the dataset-independent steps. The eligible stimuli are the
  stimulus files of the dataset minus its exclusion file, selected as `get_embeddings.py` selects
  them; the stimulus directories of a dataset must agree on them, every one must have an ISC
  file, and ISC files of other stimuli are ignored.
- **`create_isc_dataframe.py`** loads the ISC arrays into one Parquet table with one row per
  stimulus and one column, `isc`, holding its 200-value vector.
- **`compute_isc_nearest_neighbours.py`** computes, block by block, the k nearest neighbours of
  every stimulus under cosine, Pearson and Spearman similarity with the shared functions of
  `compute_nearest_neighbours.py`, and stores each neighbour with its similarity value.
- **`extract_region_isc_dataframe.py`** restricts the 200-parcel ISC table to the configured
  language or visual parcels; the region analyses then reuse the same nearest-neighbour,
  brain-model and RSA rules. Where the region outputs go is in
  [`brain_regions.md`](brain_regions.md).

## 4. Model-space similarity and nearest neighbours

[`workflow/llm_nearest_neighbours/Snakefile`](../../workflow/llm_nearest_neighbours/Snakefile)
downloads the models, extracts one vector per retained stimulus of the model's modality,
normalises the vectors for each similarity type and computes their nearest neighbours block by
block, without storing a full similarity matrix. Only the largest configured k of a dataset is
computed and stored; smaller k are prefix slices of that ordered list. The model list, with
identifiers, parameter counts and quantisation, is in [`study_overview.md`](study_overview.md),
section 3; how a text or an image becomes one vector (chunking, pooling, the BOS token, the CLS
token, the clipping of model values, the intermediate depths) is in
[`model_embeddings.md`](model_embeddings.md).

- **`download_pretrained_llm.py`** downloads the checkpoint of each configured Hugging Face model
  into a local directory, from which the embeddings are extracted.
- **`get_embeddings.py`** loads a model, quantised with `bitsandbytes` when the configuration says
  so, and extracts one vector per retained text or image, from the final layer or, when
  `relative_depth` is set, from an intermediate block (section 8.1).
  Stimuli listed in the dataset's exclusion file are skipped, and each job receives either text
  or image files, never both; the model's modality is checked against the stimulus type.
- **`compute_llm_nearest_neighbours.py`** clips the model's vectors (`capped_embedding_matrix()`,
  section 11) and computes, block by block, the k nearest neighbours of every stimulus under
  cosine, Pearson and Spearman similarity with the same shared functions as the brain side,
  storing each neighbour with its similarity value.

## 5. Brain-model alignment

[`workflow/llm_mind_alignment/Snakefile`](../../workflow/llm_mind_alignment/Snakefile) compares the
brain and model neighbourhoods: it computes the observed alignment scores, the relabelling null
distributions and the p-values, and gathers them into the summary table used by the plots. The
statistics, and the shared random stream behind every null, are in
[`statistics.md`](statistics.md), sections 1–4.

- **`compute_llm_mind_alignment_score.py`** reads the first k neighbours of every stimulus from
  the brain and model files and counts, for every shared stimulus, the neighbours they have in
  common.
- **`relabel_llm_similarity_and_compute_relabelled_llm_alignment_score.py`** builds the relabelling
  null distribution of brain-model alignment: the model's neighbours are recomputed within the
  brain's stimulus set, the brain side stays fixed and the model side is relabelled, and each
  permutation serves every k; the common-neighbour counts of all k are written to one file.
- **`compute_empirical_p_value.py`** compares the observed stimulus-level scores with their null
  distributions and computes upper-tail empirical p-values.
- **`compute_hypergeometric_p_value.py`** computes the exact upper-tail hypergeometric probability
  of each observed overlap under random neighbourhoods, a second reference for the stimulus-level
  test.
- **`aggregate_all_p_value_outputs.py`** gathers the brain-model results over datasets, models,
  stimulus types, similarity types and k into one long summary table, including the model-level
  test computed from the relabelled files (with `aggregate_alignment_scores.py`, section 11).

## 6. Model-model alignment

[`workflow/llm_llm_alignment/Snakefile`](../../workflow/llm_llm_alignment/Snakefile) measures how
far the neighbourhoods of two models agree, as a reference for the brain-model results. Its
outputs are the model-pair summary table and, for every dataset, similarity type and k, heatmaps
of the mean alignment and of the empirical p-values.

- **`compute_llm_llm_alignment_score.py`** computes, for every shared stimulus, the share of
  neighbours that two models have in common.
- **`relabel_llm_similarity_and_compute_relabelled_llm_llm_alignment_score.py`** builds the
  relabelling null of model-model alignment: both models' neighbours are recomputed on the
  stimuli they share, the first model stays fixed and the second is relabelled with the common
  relabelling stream, and each permutation serves every k.
- **`aggregate_all_llm_llm_p_value_outputs.py`** gathers the observed and relabelled model-model
  results over datasets, model pairs, similarity types and k, computes the model-level tests and
  writes the table read by the plots. It checks that each unordered pair appears once, in the
  configuration's model order.
- **Rules `compute_llm_llm_empirical_p_value` and `compute_llm_llm_hypergeometric_p_value`** reuse
  `compute_empirical_p_value.py` and `compute_hypergeometric_p_value.py` of section 5 for each
  model pair.

## 7. Representational similarity analysis (Spearman RSA)

[`workflow/spearman_alignment/Snakefile`](../../workflow/spearman_alignment/Snakefile) compares the
ranks of all brain and model pairwise similarities, at model level over the whole off-diagonal
structure and at stimulus level over each stimulus's similarity profile, separately for each
similarity type. Its outputs are the model- and stimulus-level RSA plots and the comparison of
the coefficients across similarity types. The statistic and its null are in
[`statistics.md`](statistics.md), section 6.

- **`compute_spearman_alignment_with_empirical_p_value.py`** builds the full brain and (clipped)
  model similarity matrices on the shared stimuli, computes the model-level and stimulus-level
  RSA coefficients, and relabels the model side to obtain, at both levels, the null mean, the
  null standard deviation and the upper-tail empirical p-value, counting relabelled coefficients
  equal to the observed one up to rounding ([`statistics.md`](statistics.md), section 6). It
  stops if one side's similarities have constant ranks.
- **`aggregate_all_spearman_outputs.py`** gathers the model-level results over datasets, models,
  stimulus types and similarity types into one long table (one row per statistic) with the
  observed coefficients, the null statistics and the uncorrected empirical p-values.

## 8. Additional tests

Each additional test has its own `Snakefile` under `workflow/additional_tests/` and reads the
outputs of the main workflow; only the hemodynamic shift test recomputes something upstream, the
NSD parcels, into its own folder. The definitions they share are in
[`additional_tests.smk`](../../workflow/additional_tests/additional_tests.smk). How to run them,
their settings and their outputs are in the [additional-tests guide](../guides/additional_tests.md).

### 8.1 Layer-depth test

[`workflow/additional_tests/layer_depth/Snakefile`](../../workflow/additional_tests/layer_depth/Snakefile),
with its settings in [`config/layer_depth.yaml`](../../config/layer_depth.yaml): the relative
depths, the two story datasets and the 24 language models. Every other setting comes from
`config/config.yaml`. The test adds no analysis script: it runs the main workflow once per depth,
in its own working directory `results/tests/layer_depth/depth_<D>/` (`<D>` is the depth in
percent).

- **Rule `run_layer_depth`** links the working directory of one depth to the project's `config/`,
  `resources/` and `workflow/` folders and to the existing whole-cortex and language-region brain
  results of the two datasets, then runs the main workflow there with `relative_depth` set to the
  depth and the test configuration as an overlay. The inner run may execute only the model-side
  rules, from embedding extraction to the aggregated nearest-neighbour and RSA tables, and the
  model-size rule `plot_alignment_enrichment_model_size`; the linked brain results are read but
  never recomputed or overwritten, and a missing brain file stops the run. Each depth writes the
  whole-cortex and language-region summary tables (section 9) and its model-size table under its
  own `results/tsv_summaries/`.
- **Rule `layer_depth_model_size`** gathers the model-size tables of the four depths, with the
  final-layer rows of the main table for the two story datasets and the language models, into
  `results/tests/layer_depth/model_size_within_family_spearman.tsv`, with a `relative_depth`
  column equal to 1 for the final layer.
- **Configuration key `relative_depth`** is `null` in the main analysis and set only by this test.
  When it is a number f in (0, 1], the `get_embeddings` rule passes it to `get_embeddings.py`,
  which keeps the block round(fL), with halves rounded up, and applies the model's final
  normalisation layer to every token of that block before pooling (details in
  [`model_embeddings.md`](model_embeddings.md)). When it is `null`, the rule's command is
  unchanged, so the main analysis' embeddings are not recomputed.

### 8.2 Regional crossover test

[`workflow/additional_tests/regional_crossover/Snakefile`](../../workflow/additional_tests/regional_crossover/Snakefile),
with its settings in [`config/regional_crossover.yaml`](../../config/regional_crossover.yaml): the
similarity type (Spearman), and the number of bootstrap iterations, the random seed and the
interval percentiles, shared by every dataset. It reads the brain and model nearest-neighbour
files of the main workflow, cut to every k configured for the dataset. The method and its limits are in
[`regional_crossover.md`](regional_crossover.md).

- **`regional_crossover_caption_scene.py`** computes, on Caption Scene, the stimulus-level
  enrichments of the vision and language models in the visual and language regions, the four
  cells of the crossover, the median enrichment of each model family in the visual region, and
  the stimulus bootstrap of the contrast A − C and of the interaction (A + D) − (B + C).
- **`regional_crossover_region_vs_whole_cortex.py`** computes, for each dataset with a single
  stimulus type (Narratives, Nature Stories and NSD, read from the configuration), the enrichment
  of that type's models in the matching region and in the whole cortex, and the stimulus bootstrap
  of their difference.

### 8.3 Other additional tests

Each has one `Snakefile` and, except the Shapes checks, one script, and its settings in a file of `config/` with the test's
name. The three RSA and alignment tests first recompute the published results and stop if they
differ from the main workflow's tables. What they compute, and their results, are in
[`statistics.md`](statistics.md), section 8, and, for the image overlap, in
[`fmri_preprocessing.md`](fmri_preprocessing.md).

- **`narratives_dependencies`** (`narratives_dependencies.py`): the Narratives dependency checks of
  the whole-cortex RSA: the restricted permutations, the 72 representative subsets, the RSA
  without within-block pairs or after leaving out tasks or blocks, and how far each task stands
  apart from the others.
- **`duration_length_controls`** (`duration_length_controls.py`): partial RSA controlling for story
  duration and token count in both story datasets, and the association of duration with the
  brain and model geometries and with mean ISC; its optional `--excluded_units` leaves tasks out,
  and `--repetition_time_exceptions` gives the tasks scanned with another TR than their dataset
  (`repetition_time_exceptions()` of `additional_tests.smk` builds it from the config).
- **`shapes_checks`** (five scripts and three plotting scripts of its own, settings read from
  `config/shapes_checks.yaml`, `config/narratives_dependencies.yaml` and
  `config/duration_length_controls.yaml`): seven checks on the two Shapes tasks of Narratives. `similarity_ranks.py` ranks every pair of tasks among all
  pairs of the brain and of each language model, and `plot_shapes_similarity.py` draws the
  18 × 18 heatmaps and the line plots of the Shapes rows; the rule `shapes_duration_length_controls`
  runs `duration_length_controls.py` on Narratives without the Shapes tasks; `nearest_neighbours.py`
  runs the model-level nearest-neighbour test without the Shapes tasks, after reproducing the
  published p-values on all tasks, and `plot_nearest_neighbour_enrichment.py` draws it.
  `story_window_isc.py` recomputes every task's ISC on its story window (`event_meta.json`) with
  `average_repeats_by_subject()` and `compute_leave_one_out_isc()`; `shapes_scans.py` writes the time window, participants and task
  tables after checking the BOLD sidecars against the config (`check_protocols()`) and counts the
  subjects who saw the animation first (`prior_viewing()`, from the condition order of
  `participants.tsv`); `isc_profile.py` compares each Shapes task's ISC with the 16 other tasks,
  parcel by parcel and per Yeo network, on the whole scan and on the story window, and
  `plot_isc_profile.py` draws it. The
  similarity matrices of the RSA tests come from `similarity_matrices()` in
  `workflow/libraries/relabelled_rsa.py`.
- **`narratives_block_neighbours`** (`block_neighbours.py`, blocks read from
  `config/narratives_dependencies.yaml`): the Narratives model-level nearest-neighbour test with
  related tasks controlled, after reproducing the published p-values. The model's similarity
  matrix is permuted in rows and columns together (equal to the pipeline's relabelling of its
  neighbour lists), the shared neighbours are counted for pairs of the same block and the others,
  and the *k* nearest neighbours are also taken with each task's own block masked out.
- **`untrained_models`** (`untrained_models.py`, settings in `config/untrained_models.yaml`): the
  Caption Scene model-level nearest-neighbour test of a few models with random weights beside the
  same models trained. Its embedding rule calls `get_embeddings.py` with
  `--random_initialisation_seed`; the test calls the functions of the pipeline's relabelling
  script (`compute_topk_on_concept_subset()`, `encode_brain_nearest_neighbours()`,
  `compute_relabelled_common_neighbours_for_all_k()` in
  `workflow/libraries/compute_relabelled_alignment.py`) and checks the trained models against
  their published p-values.
- **`model_dependence`** (`model_dependence.py`, no settings file of its own): for every
  Benjamini-Hochberg family of the Spearman similarity (nearest neighbours at each *k*, and RSA;
  the main run, Narratives without the Shapes tasks, and each depth of the layer-depth test),
  the matrix of the models' null scores over the relabellings they share, and from it the
  correlations between models, one test per family and the null of the numbers of significant
  models. One job per run and dataset (`model_dependence`), joined by `gather_model_dependence`.
  The nearest-neighbour nulls are read from the main workflow's relabelled files; the RSA nulls
  are recomputed by `relabelled_rsa_coefficients()` of the script, which relabels the brain once
  per relabelling for all models; without the Shapes tasks the nearest-neighbour nulls come from
  `total_common_neighbours_and_null()` in `workflow/libraries/compute_relabelled_alignment.py`.
  Every family of all tasks is checked against the published p-values.
- **`similarity_type_check`** (`similarity_type_check.py`): the Narratives local alignment of the
  language models recomputed without the highest-ISC parcels, after a log transform of the ISC,
  and with the ISC recomputed from subsampled participants.
- **`image_overlap`** (`image_overlap.py`): the COCO images shared by the retained NSD and Caption
  Scene stimuli, matched by COCO image identifier.
- **`hemodynamic_shift`** (`hemodynamic_shift.py`, settings in `config/hemodynamic_shift.yaml`):
  the NSD and Caption Scene model-level alignment with the stimulus windows shifted by each of
  the dataset's `shifts_volumes`. For NSD, `write_hemodynamic_shift_parcel_manifest` lengthens
  every window of the main parcel manifest by the largest shift and
  `extract_hemodynamic_shift_parcels` runs the main workflow's `assemble_nsd_bold.py` on it, in
  the NSD environment. For Caption Scene, `write_caption_scene_hemodynamic_shift_manifests`
  lengthens every window of `csd_events_manifest.tsv` and splits it by run, and
  `extract_caption_scene_hemodynamic_shift_run_parcels` runs `extract_caption_scene_parcels.py`
  on each run, in the Caption Scene environment, with the main workflow's sampling coordinates;
  the run keys and BOLD paths are read from `csd_events_manifest.tsv` when the Snakefile is
  parsed. `hemodynamic_shift` runs once per dataset and stimulus type (wildcards `dataset`,
  `stimuli_type`). The script cuts each shift's window out of
  the longer series and recomputes the ISC (`average_repeats_by_subject()`,
  `compute_leave_one_out_isc()`), the brain nearest neighbours
  (`compute_blockwise_topk_from_embeddings()`, at the largest *k*, then sliced) and the alignment
  (`compute_alignment_scores()`), on the whole cortex and the region of the stimulus type, and
  checks shift 0 against the published alignment of that dataset and stimulus type.

## 9. Summary tables

The summary tables are in `results/tsv_summaries/`.

- Brain-model tables without a suffix use the 200-parcel whole-cortex ISC; tables ending in
  `_language.tsv` use the 17-parcel language region and tables ending in `_vision.tsv` the
  29-parcel visual region. The suffix names the brain representation, while the `stimuli_type`
  column names the model's input; in the current workflow the two coincide by construction, but
  they are distinct quantities. The region tables come from similarities recomputed on the
  reduced vectors, not from filtering rows of the whole-cortex tables.
- The `all_*.tsv` tables have no brain-region text column and no stored number of parcels. They
  hold empirical p-values but no q-values: Benjamini-Hochberg q-values, enrichment ratios, significance
  marks and plot transforms are computed downstream, with the functions of `compute_statistics.py`
  and `compute_alignment_enrichment.py` (section 11), so the figures and the article's numbers are
  all derived from the same stored outputs.
- There are no region versions of the model-model table, since model-model alignment involves no
  brain representation. The model-model table is recognisable by its `model_1`, `model_2`,
  `stimuli_type_1` and `stimuli_type_2` columns.
- **`alignment_summaries/`** ([`Snakefile`](../../workflow/alignment_summaries/Snakefile)): the
  rule `summarise_alignment_scores` (wildcards `table` = `model_brain`, `spearman` or
  `model_model`, and `region_suffix`) runs `summarise_alignment_scores.py` on
  `all_<table>_alignment_scores<suffix>.tsv` and writes `summary_<table>_alignment_scores<suffix>.tsv`.
  The script pivots the long table to one row per model (or model pair), computes BH q-values
  within each family of [`statistics.md`](statistics.md), section 5, and writes one row per family
  and stimulus type (for model pairs, the stimulus types sorted and joined, e.g.
  `language-vision`): the median, minimum and maximum of the observed score and of the null mean
  (and, for the two nearest-neighbour tables, of the enrichment, observed score over null mean),
  `tests`, `tests_p05` and `tests_q05`. The pivot and the enrichment are
  `summarise_model_level.model_level_table()`.
  The rule `summarise_regional_alignment` runs `summarise_regional_alignment.py` on
  `all_model_brain_alignment_scores.tsv` and its region versions and writes
  `regional_alignment_summary.tsv`: one row per dataset, model class and region, over the
  model-similarity-*k* configurations tested in the region, with `configurations`, the median
  enrichment over the whole cortex and in the region, the configurations with BH q < 0.05 in each
  (correction within each dataset, model class, similarity and *k*, so the whole-cortex counts can
  exceed those of `summary_model_brain_alignment_scores.tsv`, where both classes are corrected
  together) and `share_region_higher`, the share of configurations whose regional enrichment is
  higher.
- Names such as `spearman_alignment` and `all_spearman_alignment_scores.tsv` refer to the RSA and
  are kept for compatibility; on these pages and in the article, "Spearman similarity" is one of
  the three similarity types, and the RSA is the Spearman rank correlation of two similarity
  structures.

## 10. Visualisation

[`workflow/visualisation/Snakefile`](../../workflow/visualisation/Snakefile) turns the summary
tables into the figures comparing models, datasets, similarity types and k. What every figure
shows and its layout conventions (error bars, reference lines, asterisks, box plots, scales,
model order and colours) are in [`statistics.md`](statistics.md), section 7.

- **`plot_alignment_heatmap.py`** draws the heatmaps of the mean brain-model and model-model
  alignment, with the score written in each cell and the self-comparisons left blank.
- **`plot_empirical_p_value_heatmap.py`** draws the heatmaps of the empirical p-values of
  brain-model and model-model alignment for one dataset, similarity type and k, coloured by
  −log10(p), with the q-value asterisks of the families of [`statistics.md`](statistics.md),
  section 5.
- **`plot_concept_alignment_boxplot.py`** draws the stimulus-level raw alignment as box plots with
  deterministically jittered points and a dashed line at the chance level k/(N − 1).
- **`plot_concept_alignment_enrichment_boxplot.py`** draws the stimulus-level enrichment relative
  to the relabelling null, as box plots with jittered points.
- **`plot_brain_model_alignment_enrichment_lineplot.py`** draws the model-level enrichment.
- **`plot_brain_model_alignment_lineplot.py`** draws the model-level raw alignment.
- **`plot_spearman_alignment.py`** draws the RSA: a line plot of the model-level coefficients and
  box plots with jittered points of the stimulus-level ones.
- **`plot_similarity_comparison_lineplot.py`** puts the model-level series of the three similarity
  types in one panel.
- **`plot_alignment_enrichment_model_size.py`**, run by the rule
  `plot_alignment_enrichment_model_size`, relates model-level enrichment to parameter count within
  each model family, draws the model-size line plots and writes the within-family Spearman
  correlations to `results/tsv_summaries/model_size_within_family_spearman.tsv`. The layer-depth
  test runs the same rule at every depth (section 8.1).

## 11. Shared libraries

Functions used by more than one sub-project are in
[`workflow/libraries/`](../../workflow/libraries/), so that equivalent analyses use the same code
for brain, model and model-model comparisons.

- **`compute_alignment.py`**: the neighbourhood-alignment functions: common-neighbour counts and
  alignment scores, reading the observed and relabelled score files, and the mean and standard
  error of each model's scores with their hypergeometric expectation k/(N − 1), for the plots.
- **`compute_nearest_neighbours.py`**: the nearest-neighbour operations: the block-by-block top-k
  search (ties at the k-th position follow the order returned by `argpartition`; a stimulus with
  a non-finite or constant vector stops the search), writing and reading the neighbour files
  (which hold the largest configured k, read as prefix slices), and relabelling neighbour sets.
- **`compute_similarity.py`**: the similarity functions and their normalisations, and
  `capped_embedding_matrix()`, which clips every model vector to ±c before any similarity is
  computed (c is the mean over stimuli of each vector's 95th percentile of absolute values). It is
  used by `compute_llm_nearest_neighbours.py`, `compute_relabelled_alignment.py` and
  `compute_spearman_alignment_with_empirical_p_value.py`, so the observed neighbours, the
  relabelled neighbours and the RSA use the same clipped vectors. Brain vectors are not clipped.
- **`compute_statistics.py`**: the upper-tail empirical p-value (1 + c)/(1 + R), where c is the
  number of relabelled statistics at least as large as the observed one, counted by the calling
  script; the Benjamini-Hochberg step-up procedure, with q-values capped at 1; and a validated
  reader of the model-level empirical p-values of the summary table, with their q-values within a
  family, used by the plots.
- **`fmri_processing.py`**: the parcel-extraction operations shared by the dataset branches.
- **`compute_isc.py`**: loads and validates the parcel time series, truncates them when the
  Narratives branch asks for it, averages repeated runs or presentations within subject, and
  computes the leave-one-subject-out Pearson ISC from centred sums; a constant time course raises
  an error instead of a fallback value.
- **`manage_model_metadata.py`**: parses the configured parameter counts, finds each model's
  family from its identifier, builds model labels and orders the models by family and parameter
  count for the plots.
- **`validate_data.py`**: validation of tabular and similarity data.
- **`visualisation_utils.py`**: the shared plot conventions and helpers: titles and axis labels,
  stimulus-type colours and markers, significance asterisks and their legend, contrasting
  annotation colours and deterministic jitter.
- **`aggregate_alignment_scores.py`**: validates and combines the stimulus-level empirical and
  hypergeometric outputs, derives the model-level statistics from complete relabellings, and
  serves both the brain-model and the model-model tables.
- **`compute_alignment_enrichment.py`**: model- and stimulus-level enrichment with a common
  model-specific empirical-null denominator, and the null variability and shared enrichment axis
  used by the plots.
- **`compute_relabelled_alignment.py`**: the relabelling engine of the nearest-neighbour tests; it
  recomputes neighbours within the shared stimulus set and reuses each permutation for every
  configured k. `total_common_neighbours_and_null()` gives the additional tests one model's
  summed common neighbours among a set of stimuli and their value in every relabelling.
- **`relabelled_rsa.py`**: the RSA helpers of the additional tests: brain and capped model
  similarity matrices read as the RSA rule reads them, rank transforms (`pair_ranks()` for the
  pairs of a subset of units), relabelled coefficients,
  the permutation stream, and a check that every recomputed coefficient matches the published one
  within 1e-5. It also defines `RSA_TIE_TOLERANCE`, the distance below the observed coefficient
  within which a relabelled coefficient counts as equal to it, which the RSA rule's script,
  the duration and length test and the similarity-type test import as well.
- **`path_metadata.py`**: parses dataset, model, stimulus type, similarity type and k from output
  paths and pairs observed with relabelled results.
- **`parquet_io.py`**: `read_parquet()`, which reads every Parquet table through a pyarrow
  filesystem, avoiding a deadlock at interpreter exit.
- **`spearman_scores.py`**: reads and validates the model- or stimulus-level RSA tables of one
  dataset for the plots, with a label naming each model and stimulus type.
- **`summarise_model_level.py`**: `summarise_model_level()`, which summarises a model-level table
  over its models (median, minimum and maximum of each statistic, tests, tests with p < 0.05 and
  q < 0.05); used by the summary rule and the Narratives dependency test.
- **`code_version.py`**: hashes the rule-writing functions and scripts, with the project libraries
  they import, so that Snakemake reruns a job when its code changes (see the
  [running guide](../guides/running_and_troubleshooting.md), section 2).

## 12. Documentation check

`workflow/documentation_checks/Snakefile`, not part of the main workflow, has one rule,
`check_documentation`, in the numeric environment of the alignment step. Its script,
`check_documentation.py`, receives the whole config as JSON (`json.dumps(config)` passed through a
function, so that Snakemake does not read its braces as wildcards), since that environment has no
YAML reader. It counts each dataset from its `isc_inputs.tsv` and a manifest with one row per
presentation, named in the Snakefile (`PRESENTATION_MANIFESTS`), whose columns are in the script
(`PRESENTATION_COLUMNS`); for Narratives the time points are read from the parcel files. It writes
`results/tsv_summaries/dataset_counts.tsv`, replaces the generated blocks of `study_overview.md`
(`replace_block()`), checks the parameter rows of its section 4 (`parameter_problems()`) and the
relative links of `README.md` and `docs/` (`broken_links()`), and exits with the list of problems.
A rule without a conda environment is not used because on the frontend its `python3` is the
system Miniconda's, which lacks NumPy.

## 13. Dataset download

`workflow/dataset_download/Snakefile`, not included by the top-level Snakefile and run on its own
before the pipeline, downloads the four datasets into `resources/datasets/`. It reads
`config/config.yaml` and the overlay `config/dataset_download.yaml` (`narratives_release_tasks`);
every rule that runs a tool uses `envs/dataset_download_environment.yaml`. The paths of the
Narratives release files it copies (`scan_exclude.json`, `event_meta.json`, `participants.tsv`)
are read from the `narratives:` keys of the main config, so they are the files the pipeline
reads. Two scripts:

- `scripts/make_narratives_manifest.py` (checkpoint `make_narratives_manifest`): lists the
  Narratives BOLD runs and transcripts to fetch in `resources/narratives_files.tsv`, filtering
  the BOLD runs of the DataLad clone by the subject count, tasks plus release task labels, run
  tags, space, resolution and descriptor passed as params, and naming each run after the story
  in its events file.
- `scripts/download_caption_scene_dataset.sh` (rule `all_caption_scene`): downloads every URL of
  `config/caption_scene_dataset_links.txt` with `wget`, skipping existing files and retrying on
  HTTP 429.

The other rules run their tools in `shell:` blocks: DataLad for the Narratives clone and files,
`cp` for the Narratives release files, `7zz` for `CSD.rar`, `wget` and `unzip` for the Nature
Stories archive, and `aws s3` for the TextGrids and NSD. What each rule downloads is in
[`downloads.md`](downloads.md).

## 14. Sources

Taken from Appendix A ("Workflow Implementation and Script Inventory") of the manuscript draft of
2026-12-09. On 2026-12-10 every description was checked against the code of commit `20d9d89`
(the same code as `2ad6172`), and every script, rule and library module is listed. The dataset,
nearest-neighbour, relabelling and RSA code was read in full; the plotting scripts, the plotting
helpers and the additional-test scripts were checked through their functions, comments and
outputs.

## Changes

### 2026-12-10 12:00 — page created

The workflow and script inventory moved here from Appendix A of the manuscript, which is to be
removed from the article. Method details that already had a home are linked instead of copied.
`relabelled_rsa.py` was added.

### 2026-12-10 15:15 — Narratives dependency test: nearest-neighbour alignment without Shapes

The `narratives_dependencies` entry lists the new nearest-neighbour test without the Shapes tasks.

### 2026-12-10 16:00 — descriptions checked against the code

Every description was compared with its script. Corrected: `create_isc_manifest.py` lists the ISC
files of the eligible stimuli instead of finding them; `create_isc_dataframe.py` stores each
vector in one `isc` column, not one column per parcel; `spearman_scores.py` reads the RSA tables
for the plots and computes nothing; `parquet_io.py` only reads; the NSD mapping uses `nsdcode`'s
`interp_wrapper` with NSD's transform, not `NSDmapdata`; the template is downloaded with `curl`
and the registration QC plot is drawn by the registration rule. Completed: the event windows and
stimulus retention of both manifests, the field-of-view threshold, the boundary search, the
relabelling of each null, the clipping and quantisation of the model side, the RSA null at both
levels, the checks against the published results in the additional tests, and the plotting and
library helpers. The section on the local script that ran the tests is removed.

### 2026-12-10 16:05 — summary tables over the models

Section 9 describes the new `alignment_summaries/` sub-project and its `summary_*.tsv` tables;
section 11 the new library `summarise_model_level.py`.

### 2026-12-10 17:10 — layer-depth results in one folder

Section 8.1: the depth directories are now `results/tests/layer_depth/depth_<D>/` and the
combined model-size table `results/tests/layer_depth/model_size_within_family_spearman.tsv`, so
that the test has one folder in `results/tests/`.

### 2026-12-14 15:30 — Shapes checks test

Section 8.3: the checks on the Shapes tasks moved out of `narratives_dependencies` (nearest-neighbour
test, similarity ranks) and `duration_length_controls` (the run without Shapes) into the new
`shapes_checks` test, which also draws 18 × 18 similarity heatmaps; `similarity_matrices()` moved
from the dependency script to `workflow/libraries/relabelled_rsa.py` so that both tests use it.

### 2026-12-14 16:05 — regional crossover at every neighbourhood size

Additional tests, regional crossover: the test reads the nearest-neighbour files cut to every *k*
configured for the dataset, no longer at the stored largest *k* only.

### 2026-12-14 16:30 — related-tasks neighbour test

Additional tests: new entry for `narratives_block_neighbours`.

### 2026-12-14 17:00 — untrained-models test

Additional tests: new entry for `untrained_models`; `encode_brain_nearest_neighbours()` moved
from the pipeline's relabelling script into `workflow/libraries/compute_relabelled_alignment.py`.

### 2026-12-14 19:20 — model-dependence test

Additional tests: new entry for `model_dependence`. Shared libraries:
`total_common_neighbours_and_null()` added to `compute_relabelled_alignment.py` (taken from the
Shapes checks' nearest-neighbour script, which now calls it) and `pair_ranks()` moved from the
dependency script to `relabelled_rsa.py`.

### 2026-12-15 06:30 — ties in the RSA test

Section 7 and the shared libraries: `compute_spearman_alignment_with_empirical_p_value.py` now
counts a relabelled coefficient within `RSA_TIE_TOLERANCE` (new constant of `relabelled_rsa.py`)
below the observed one as at least as large, at model and concept level; before, the comparison
was exact and such ties were counted or not according to rounding.

### 2026-12-15 06:57 — the similarity-type test imports the tie tolerance

Shared libraries: `similarity_type_check.py` now imports `RSA_TIE_TOLERANCE` from
`relabelled_rsa.py` in place of the same value written as a number. No change of behaviour.

### 2026-12-15 14:30 — hemodynamic shift test and documentation check

Section 8: the hemodynamic shift test, the only additional test that recomputes something upstream
(the NSD parcels, in its own folder). New section 12: the documentation check; the sources are now
section 13.

### 2026-12-15 15:10 — Shapes checks extended; repetition-time exception

Section 8.3: the `shapes_checks` entry lists the four new scripts (story-window ISC, scans and
participants, ISC profile and its plot) and its settings file `config/shapes_checks.yaml`; the
`duration_length_controls` entry describes `--repetition_time_exceptions`.

### 2026-12-15 15:45 — functions of the story-window ISC

Section 8.3: `story_window_isc.py` calls `average_repeats_by_subject()` and
`compute_leave_one_out_isc()` of `workflow/libraries/compute_isc.py`, not
`compute_isc_from_files()`, which cannot cut the scans to a window.

### 2026-12-16 12:30 — dataset download sub-project

New section 13 on `workflow/dataset_download/`, its config overlay, environment and two scripts;
Sources renumbered to 14.

### 2026-12-16 18:30 — hemodynamic shift test on Caption Scene

Section 8, `hemodynamic_shift`: the Caption Scene rules (per-run manifests and extraction) and the
per-dataset, per-stimulus-type alignment rule.

### 2026-12-16 18:15 — enrichment in the summary tables, regional summary table

Section on `alignment_summaries/`: the nearest-neighbour summary tables gain the median, minimum
and maximum enrichment, and the new rule `summarise_regional_alignment` writes
`regional_alignment_summary.tsv`, so the article's regional table is produced by the workflow
instead of being computed by hand.

### 2026-12-18 10:46 — NSD window shift

`make_nsd_manifest.py`: the window starts 2 volumes after the image onset.
