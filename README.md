# LLMmind

> *Written with AI assistance (Claude Code). See [`docs/AI_USAGE.md`](docs/AI_USAGE.md).*

A Snakemake pipeline that measures how well the internal representations of
pretrained language and vision models align with human brain activity, using
nearest-neighbour structure in representational space as the basis for
comparison. (Directory and rule names say `llm` for any model, language or
vision.)

For each (dataset, model, similarity metric, neighbourhood size) combination,
the pipeline:

1. Extracts per-stimulus brain representations from fMRI data: for each
   stimulus, the inter-subject correlation (ISC) of 200 brain parcels.
2. Extracts model embeddings for the same stimuli from a set of pretrained
   language and vision models.
3. Computes nearest-neighbour graphs in both spaces (brain and model) under a
   chosen similarity metric (cosine, Pearson or Spearman).
4. Scores brain-model alignment as the overlap between the two
   nearest-neighbour graphs, with empirical (permutation-based) and
   hypergeometric significance testing.
5. Also computes model-model alignment (how similar two models'
   representational geometries are) and Spearman rank-correlation alignment as
   a complementary metric.
6. Produces summary tables and plots (heatmaps, line plots, boxplots) across
   models, datasets and similarity metrics.

## Documentation

- [`docs/guides/running_and_troubleshooting.md`](docs/guides/running_and_troubleshooting.md)
  — how to run parts of the pipeline, when Snakemake reruns a job, the
  settings that change many results, the software environments, model
  limitations, what to do when a run fails, and the documentation check
- [`docs/guides/downloading_datasets.md`](docs/guides/downloading_datasets.md)
  — how to download the four datasets with the download sub-project, keep data
  on another disk or point the config at data downloaded elsewhere, restart a
  download, and avoid downloading again
- [`docs/guides/additional_tests.md`](docs/guides/additional_tests.md)
  — how to run each test outside the main pipeline (the layer-depth test, the
  robustness tests, the image overlap test, the regional crossover test, the
  model-dependence test): settings, outputs and reruns
- [`docs/reference/study_overview.md`](docs/reference/study_overview.md)
  — start here to write the article: study design, datasets, models, parameters,
  which page covers each part of the article, which numbers the workflow
  reproduces, limitations and references. The `docs/reference/` pages are the
  main source for the article
- [`docs/reference/fmri_preprocessing.md`](docs/reference/fmri_preprocessing.md)
  — what each dataset's authors did to the BOLD data before this workflow, and
  what the workflow itself does, up to the ISC (a source for the methods
  section)
- [`docs/reference/nature_stories_stimuli.md`](docs/reference/nature_stories_stimuli.md)
  — where the Nature Stories transcripts come from (a separate release from
  the fMRI data) and the check that both describe the same stimuli
- [`docs/reference/model_embeddings.md`](docs/reference/model_embeddings.md)
  — how each model turns a stimulus into one vector: chunking, pooling
  (including the BOS token) and the CLS token of vision models (a source for
  the methods section)
- [`docs/reference/brain_regions.md`](docs/reference/brain_regions.md)
  — the language and visual brain regions: which parcels, how their ISC is
  taken from the whole-cortex ISC, and where their results go
- [`docs/reference/statistics.md`](docs/reference/statistics.md)
  — alignment scores, the relabelling and Spearman nulls, the empirical and
  hypergeometric tests, enrichment, the Benjamini-Hochberg families, and what
  every figure shows and how it is laid out (a source for the methods section)
- [`docs/reference/regional_crossover.md`](docs/reference/regional_crossover.md)
  — the regional crossover test, a collaborator's analysis: every model class in
  every brain region on Caption Scene, and region vs whole cortex on Narratives,
  Nature Stories and NSD, with its limits
- [`docs/reference/downloads.md`](docs/reference/downloads.md)
  — what the download sub-project fetches for each dataset, from where, rule
  by rule, and what is downloaded but not used
- [`docs/reference/workflow_implementation.md`](docs/reference/workflow_implementation.md)
  — how the workflow is put together: each sub-project's Snakefile, and what
  every script, rule and shared library module does
- [`docs/reference/clean_run_duration.md`](docs/reference/clean_run_duration.md)
  — how long a clean run takes on node5 (about 33 h), rule by rule
- [`docs/changelog/developers/`](docs/changelog/developers/) and
  [`docs/changelog/users/`](docs/changelog/users/) — one file per day with
  changes, technical and plain-language. Each file name lists the kinds of
  change made that day (`new_feature`, `bugfix`, `optimisation`, `refactor`,
  `removal`, `documentation`)
- [`docs/AI_USAGE.md`](docs/AI_USAGE.md) — how AI coding assistants were used
  in this project, and the date and model of the latest AI edit of every file

## Repository layout

```
config/                     Snakemake configuration (config.yaml; one overlay per additional test, such as layer_depth.yaml,
                             and dataset_download.yaml with caption_scene_dataset_links.txt for the downloads)
workflow/
  Snakefile                 Top-level Snakefile: wires up all modules and the `all` rule
  libraries/                Shared Python helper modules (similarity, alignment,
                             nearest-neighbours, statistics, plotting utilities)
  dataset_processing/       Per-dataset rules: turn raw fMRI + stimuli into
                             brain representations (one subdirectory per dataset)
    caption_scene_dataset/
    narratives_dataset/
    nature_stories_dataset/
    nsd_data_dataset/
  isc_nearest_neighbours/   Nearest-neighbour graphs over brain (ISC) representations
  llm_nearest_neighbours/   Model download + embedding extraction + nearest-neighbour graphs
  llm_mind_alignment/       Brain-model alignment scoring and significance testing
  llm_llm_alignment/        Model-model alignment scoring
  spearman_alignment/       Spearman rank-correlation alignment (model- and concept-level)
  alignment_summaries/      Summaries over the models of the model-level summary tables
  visualisation/            Plotting rules (heatmaps, line plots, boxplots)
  additional_tests/         Tests outside the main pipeline, one folder and
                             Snakefile per test: layer_depth/,
                             narratives_dependencies/,
                             duration_length_controls/,
                             similarity_type_check/, image_overlap/,
                             regional_crossover/, shapes_checks/,
                             narratives_block_neighbours/,
                             untrained_models/, model_dependence/,
                             hemodynamic_shift/;
                             additional_tests.smk holds
                             their shared definitions
  dataset_download/         Downloads the four datasets into resources/datasets/
                             (not part of the main pipeline; run it first)
  documentation_checks/     Writes the dataset counts, regenerates the
                             generated tables of the study overview and
                             checks its parameters and the links of the
                             documentation (not part of the main pipeline)
  envs/                     Base environment for running Snakemake itself
                             (LLMmind_project_environment.yaml spec + the
                             materialized LLMmind_project/ conda prefix,
                             which is not tracked in git)
resources/                  Inputs — not tracked in git
  atlases/                  Downloaded brain parcellation atlases and MNI template
  datasets/                 Raw dataset inputs (fMRI + stimuli)
  models/                   Downloaded pretrained model weights
results/                    Pipeline outputs — not tracked in git, except the
                             written documents in them (`*.md`: reports, READMEs)
docs/
  guides/                   How to download the datasets, run the pipeline and the additional tests,
                             and fix failed runs
  reference/                How the study and the workflow work: study overview, fMRI processing, stimuli,
                             embeddings, brain regions, statistics, regional crossover, workflow
                             implementation, run duration
  changelog/                Developer- and user-facing changelogs, one file per day
  AI_USAGE.md               AI assistance policy and per-file AI edit list
```

## Modules

The pipeline is split into Snakemake modules under `workflow/`, each included
from the top-level `Snakefile` and each corresponding to one step above.

### `dataset_processing/<dataset>/`

One subdirectory per dataset. Each builds manifests that match scan files to
stimuli and exclude unusable subjects, runs and stimuli; extracts the mean
signal of each Schaefer parcel; and computes the leave-one-subject-out ISC per
stimulus and parcel. It also prepares the matching stimuli (transcripts for
the language datasets, images for the vision datasets) for the embedding step.
The details, dataset by dataset, are in
[`fmri_preprocessing.md`](docs/reference/fmri_preprocessing.md).

Dropped stimuli are listed in the dataset's `excluded_stimuli` file, which
both the brain and the model side skip (see
[`model_embeddings.md`](docs/reference/model_embeddings.md)).

### `isc_nearest_neighbours/`

Takes the per-dataset ISC vectors, computes stimulus-stimulus similarity and
builds the brain-side nearest-neighbour graphs, for the whole cortex and for
the region of each stimulus type, whose ISC it takes from the whole-cortex one
(see [`brain_regions.md`](docs/reference/brain_regions.md)).

### `llm_nearest_neighbours/`

Downloads each configured model (`download_pretrained_llm`), extracts its
embeddings for the same stimuli (`get_embeddings`, see
[`model_embeddings.md`](docs/reference/model_embeddings.md)), computes
embedding-embedding similarity and builds the model-side nearest-neighbour
graphs.

### `llm_mind_alignment/`

Scores brain-model alignment as the overlap between the brain and model
nearest-neighbour graphs, with empirical (permutation-based) and
hypergeometric significance testing.

### `llm_llm_alignment/`

Scores model-model alignment with the same tests, reusing the
`llm_mind_alignment/` p-value scripts. Pairs are formed between
*(model, stimulus type)* entries, so on a dataset with both text and image
stimuli a language model is also compared with a vision model.

### `spearman_alignment/`

A complementary alignment metric: the Spearman rank correlation between the
brain's and the model's similarity structures, at model and concept level,
with empirical significance testing.

### `alignment_summaries/`

Summarises each model-level summary table over its models: per configuration and stimulus type,
the median, minimum and maximum score and the number of tests significant before and after
Benjamini-Hochberg correction (see [`statistics.md`](docs/reference/statistics.md), section 5).

### `visualisation/`

Produces the plots listed under [Outputs](#outputs).

### `libraries/`

Shared Python helper modules used across all of the above.

## Datasets

Four naturalistic fMRI datasets, each configured under its own key in
`config/config.yaml`:

- `caption_scene` — image/caption viewing task (language + vision stimuli)
- `narratives` — spoken story listening (language stimuli)
- `nature_stories` — spoken story listening (language stimuli)
- `nsd_data` — Natural Scenes Dataset (vision stimuli)

Each entry defines the stimuli directories (by modality), subject count,
exclusion lists, acquisition parameters (TR, event duration, etc.) and the
neighbourhood sizes (`number_of_neighbours`) to evaluate. Which stimuli are
kept is described in
[`fmri_preprocessing.md`](docs/reference/fmri_preprocessing.md).

## Input data

None of the raw fMRI/stimuli datasets are tracked in git — they must be
present under `resources/datasets/` before the first run. The download
sub-project, `workflow/dataset_download/`, puts them there (see
[Running the pipeline](#running-the-pipeline)), except the English Caption
Scene captions (see below). `resources/models/`
(pretrained model weights) and `resources/atlases/` (brain atlases and the MNI
template, see [`fmri_preprocessing.md`](docs/reference/fmri_preprocessing.md))
do **not** need to be supplied manually: they are downloaded automatically
the first time they're needed (internet access is required on first run).
`results/` is fully generated by the pipeline and can be empty/absent.

The four datasets come from these public releases:

- **Caption Scene**: "CSD: Caption Scene Dataset", ScienceDB, DOI
  `10.57760/sciencedb.27580` (Li et al., *Sci. Data*, 2026,
  doi:10.1038/s41597-026-07248-6). The release has one folder per version;
  the files below are from version `V1`.
- **Narratives**: OpenNeuro `ds002345` (DOI
  `10.18112/openneuro.ds002345.v1.1.4`; Nastase et al., *Sci. Data* 8, 250,
  2021), downloaded with DataLad from
  `https://datasets.datalad.org/labs/hasson/narratives`, the authors' DataLad
  copy, which includes the `derivatives/afni-smooth/` files and
  `code/scan_exclude.json`.
- **Nature Stories**: "Nature story listening 3T fMRI data", G-Node GIN, DOI
  `10.12751/g-node.t4wew2` (archive `10.12751_g-node.t4wew2.zip`). The
  TextGrids come from OpenNeuro `ds003020` (see
  [`nature_stories_stimuli.md`](docs/reference/nature_stories_stimuli.md)).
- **NSD**: Natural Scenes Dataset (Allen et al., *Nat. Neurosci.* 25, 116–126,
  2022), public AWS S3 bucket `s3://natural-scenes-dataset` (region
  `us-east-2`, no AWS account needed). Its terms of use require filling in the
  NSD Data Access Agreement at <https://naturalscenesdataset.org/>.

Licences: Narratives is released under CC0 (`dataset_description.json` of the
release), Nature Stories under CC0 1.0 (the `LICENSE` file of the archive),
and the Caption Scene data under CC BY 4.0 (the
[ScienceDB record](https://www.scidb.cn/en/detail?dataSetId=3608457c9c5e4c078ecca153c3413b1b);
the article itself is CC BY-NC-ND 4.0). NSD is covered by its Data Access
Agreement.

They need the following raw files, at these exact paths relative to
`resources/datasets/`:

**Caption Scene dataset** (`caption_scene_dataset/`)

- Preprocessed BOLD:
  `V1/derivatives/pp_data/sub-*/func/sub-*_ses-*_task-CSD_run-*.nii.gz`
- Run/event tables:
  `V1/stimuli/CSD/sub-{subject}/subject{subject}_run{run}.txt`
- Stimulus images:
  `V1/stimuli/COCO_CN/All_images_480/`
- Caption table:
  `V1/stimuli/COCO_CN/Translated_Image_Caption_pairs.tsv`
- T1w scans, used to register each subject to MNI:
  `V1/sub-{subject}/anat/sub-{subject}_ses-01_run-001_T1w.nii.gz`

**Narratives dataset** (`narratives_dataset/`)

- Preprocessed BOLD:
  `derivatives/afni-smooth/sub-{subject}/func/sub-{subject}_task-{task}{run_tag}_space-MNI152NLin2009cAsym_res-native_desc-clean_bold.nii.gz`
- Original transcripts:
  `stimuli/transcripts/*_transcript.txt`
- Scan exclusion metadata:
  `scan_exclude.json`
- Release metadata, read only by the Shapes checks (an additional test): the
  story onset and duration of every task, `code/event_meta.json`; the
  participants table, `participants.tsv`; and the BOLD sidecars of the raw
  scans, `sub-{subject}/func/sub-{subject}_task-{task}{run_tag}_bold.json`

**Nature Stories dataset** (`nature_stories_dataset/`)

- Subject BOLD responses:
  `responses/S01_BOLD.hdf` … `responses/S11_BOLD.hdf`
- Subject mapper files:
  `mappers/S01_mappers.hdf` … `mappers/S11_mappers.hdf`
- Run/story onset metadata:
  `responses/run_onsets.json` (the workflow writes a corrected copy,
  `responses/new_run_onsets.json`, next to it; see
  [`fmri_preprocessing.md`](docs/reference/fmri_preprocessing.md#corrected-nature-stories-story-boundaries))
- Source TextGrid stimulus files:
  `stimuli/textgrids/<story>.TextGrid`, from OpenNeuro `ds003020`, not from
  the fMRI archive (see
  [`nature_stories_stimuli.md`](docs/reference/nature_stories_stimuli.md))

**NSD dataset** (`nsd_data_dataset/`)

- Functional design files, subjects `subj01`–`subj08`:
  `nsddata_timeseries/ppdata/subjXX/func1pt8mm/design/design_session*_run*.tsv`
- Matching BOLD timeseries:
  `nsddata_timeseries/ppdata/subjXX/func1pt8mm/timeseries/timeseries_session*_run*.nii.gz`
- Stimulus images:
  `nsddata_stimuli/stimuli/nsd/nsd_stimuli.hdf5`
- Functional-to-MNI mapping data, used internally (via the `nsdcode`
  package) to register each subject's BOLD data into MNI space:
  `nsddata/ppdata/subjXX/transforms/`

Everything else under a dataset directory (e.g. `.stimuli_ready`,
`excluded_stimuli.txt`, renamed/derived transcripts) is generated by the
pipeline itself and must **not** be supplied manually. In particular,
`excluded_stimuli.txt` is rewritten from the stimulus-inclusion rules
(see [`dataset_processing/<dataset>/`](#dataset_processingdataset)); do
not edit it by hand to exclude stimuli.

### Organising the input data on disk

`resources/datasets/` is expected to contain one directory per dataset,
named exactly as above:

```
resources/datasets/
├── caption_scene_dataset/
├── narratives_dataset/
├── nature_stories_dataset/
└── nsd_data_dataset/
```

The download sub-project writes there, plus the DataLad clone of
Narratives in `narratives_clone/`. It is kept out of the main pipeline on
purpose: the datasets are very large (about 1.1 TB with the archives), and a run
of the pipeline should not fill a disk by mistake. To keep the data on another
disk, make `resources/datasets` (or one dataset directory inside it) a
symbolic link to that disk before downloading. Data already downloaded
elsewhere can also be linked there, or found through the input paths in
`config/config.yaml`. How, the config keys of each dataset, and the links
used in this lab are in the
[downloading guide](docs/guides/downloading_datasets.md#2-keeping-the-data-on-another-disk).

### Input files that are not plain downloads

The download sub-project obtains some of the files listed above from the
public releases with an extra step, which must be repeated by hand when the
data are downloaded some other way:

- **`caption_scene_dataset/V1/stimuli/CSD/`**: extracted from the archive
  `V1/stimuli/CSD.rar` of the Caption Scene release, inside `V1/stimuli/`
  (for example `unrar x CSD.rar`).
- **`narratives_dataset/scan_exclude.json`**: a copy of
  `code/scan_exclude.json` from the Narratives DataLad dataset, where it is
  tracked in git and needs no `datalad get`.
- **`narratives_dataset/code/event_meta.json`, `participants.tsv` and
  `sub-*/func/*_bold.json`**: copies of the same files of the Narratives
  DataLad dataset, also tracked in git there; the sidecars keep their
  `sub-*/func/` paths.

One file is not in any public release:
`caption_scene_dataset/V1/stimuli/COCO_CN/Translated_Image_Caption_pairs.tsv`,
the English translation of the captions (the release has the Chinese captions
only, in `Image_caption_pairs.tsv`). It was obtained from the dataset
authors. Put it in place by hand before running the pipeline.

## Models

Models are declared under `models:` in `config/config.yaml`, each with a
Hugging Face identifier, modality (`language` or `vision`), optional
quantization method and parameter count. Currently configured: the BLOOMZ,
OpenLLaMA and Gemma (Gemma, Gemma 2, Gemma 3, Gemma 3n, Gemma 4) language
model families; the CLIP, DINOv2 and ImageNet-21K ViT vision model families
(full list in [`study_overview.md`](docs/reference/study_overview.md), section 3).
Models are downloaded on demand by the `llm_nearest_neighbours` module.

A model runs on the stimulus type of a dataset that matches its modality:
`language` models on text, `vision` models on images. Every output file names
a model together with its stimulus type, as `<model>-<stimuli_type>` (for
example `clip_b-vision`). To add a model, add its block to the config and
rerun; multimodal and mixture-of-experts models are not supported (see the
[guide](docs/guides/running_and_troubleshooting.md#5-model-limitations)).

## Setup

The project uses a base environment for running Snakemake itself at
`workflow/envs/LLMmind_project`, specified by
`workflow/envs/LLMmind_project_environment.yaml` (Python and `snakemake`).

```bash
# create the base environment from its spec (first time only)
conda env create -f workflow/envs/LLMmind_project_environment.yaml -p workflow/envs/LLMmind_project

# activate it (see .envrc for the expected path)
conda activate workflow/envs/LLMmind_project
```

If you use [direnv](https://direnv.net/), `.envrc` activates this environment
automatically when you `cd` into the project. Every rule that runs a script declares its own
pinned `conda:` environment (`workflow/*/envs/*.yaml`), which Snakemake
creates automatically with `--use-conda`; the few small rules that run no
script (lists, manifests, flag files, one download and one copy) run in the
base environment (see the
[guide](docs/guides/running_and_troubleshooting.md#4-software-environments)).

## Running the pipeline

From the project root, with the base environment active, first download the
datasets, then put the English Caption Scene captions in place (see
[Input data](#input-files-that-are-not-plain-downloads)), then run the
pipeline:

```bash
# 1. download the four datasets into resources/datasets/ (dry run first)
snakemake -s workflow/dataset_download/Snakefile --use-conda --cores <N> -n
snakemake -s workflow/dataset_download/Snakefile --use-conda --cores <N>

# 2. dry run of the pipeline, to see what would be executed
snakemake --use-conda --cores <N> -n

# 3. run the pipeline
snakemake --use-conda --cores <N>
```

Once the captions are in place, the download and the pipeline can also run
with one command; the pipeline starts only if the download succeeded:

```bash
snakemake -s workflow/dataset_download/Snakefile --use-conda --cores <N> && snakemake --use-conda --cores <N>
```

Never force the download rules (`--forceall`, `--forcerun`): they would
download again, and the newer files would rerun the whole pipeline (see the
[downloading guide](docs/guides/downloading_datasets.md)).

The additional tests are outside the main pipeline and have their own
Snakefiles in `workflow/additional_tests/`; each runs on its own (the
layer-depth test needs the GPU):

```bash
snakemake -s workflow/additional_tests/<test>/Snakefile --use-conda --cores <N>
```

How to run each one, its settings and its outputs are in the
[additional-tests guide](docs/guides/additional_tests.md).

All pipeline behaviour (datasets, models, similarity metrics, neighbourhood
sizes, number of permutations) is set in `config/config.yaml`; no code changes
are needed to add a model or adjust a dataset. Partial runs, rerun behaviour,
the settings that rebuild many results, the configuration checks and the
fixes for common failures are in
[`running_and_troubleshooting.md`](docs/guides/running_and_troubleshooting.md).

## Outputs

Key outputs land under `results/`. Per-configuration files carry the
similarity metric (`cosine`, `pearson` or `spearman`) in their name; the
combined summary tables have a `similarity_type` column instead.

Where each module of the main pipeline writes its results, and which page describes its method and
results (`<type>` is `language` or `vision`):

| Module | Snakefile | Outputs | Method and results |
|---|---|---|---|
| Dataset processing | `workflow/dataset_processing/<dataset>/Snakefile` | `results/mind/<dataset>/`: `manifests/`, `parcels/`, `isc/` (Caption Scene also `registration/` and `intermediate_files/`; Nature Stories also `qc/`) | [`fmri_preprocessing.md`](docs/reference/fmri_preprocessing.md), section 2 |
| Brain nearest neighbours | `workflow/isc_nearest_neighbours/Snakefile` | `results/mind/<dataset>/isc_dataframe.parquet` and `isc_<similarity>_nearest_neighbours.parquet`; the same for the regions in `results/<type>_mind/<dataset>/` | [`fmri_preprocessing.md`](docs/reference/fmri_preprocessing.md), section 2; [`brain_regions.md`](docs/reference/brain_regions.md), section 3 |
| Model embeddings and nearest neighbours | `workflow/llm_nearest_neighbours/Snakefile` | `results/<type>_models/<dataset>/embeddings/` and `<similarity>_nearest_neighbours/` | [`model_embeddings.md`](docs/reference/model_embeddings.md) |
| Brain-model alignment | `workflow/llm_mind_alignment/Snakefile` | `results/alignment_scores/` (brain-model files), `results/alignment_scores_<type>/`; `results/tsv_summaries/all_model_brain_alignment_scores*.tsv` | [`statistics.md`](docs/reference/statistics.md), sections 1–5; regions: [`brain_regions.md`](docs/reference/brain_regions.md), section 4 |
| Model-model alignment | `workflow/llm_llm_alignment/Snakefile` | `results/alignment_scores/` (model-model files); `results/tsv_summaries/all_model_model_alignment_scores.tsv` | [`statistics.md`](docs/reference/statistics.md), sections 1–5 |
| Spearman RSA | `workflow/spearman_alignment/Snakefile` | `results/spearman_alignment_scores/`, `results/spearman_alignment_scores_<type>/`; `results/tsv_summaries/all_spearman_alignment_scores*.tsv` | [`statistics.md`](docs/reference/statistics.md), section 6 |
| Summaries over the models | `workflow/alignment_summaries/Snakefile` | `results/tsv_summaries/summary_*.tsv`, `regional_alignment_summary.tsv` | [`statistics.md`](docs/reference/statistics.md), section 5; [`brain_regions.md`](docs/reference/brain_regions.md), section 4 |
| Figures and model-size analysis | `workflow/visualisation/Snakefile` | `results/pictures/`; `results/tsv_summaries/model_size_within_family_spearman.tsv` | [`statistics.md`](docs/reference/statistics.md), section 7; model size: section 8 |
| Documentation check (not part of the main pipeline) | `workflow/documentation_checks/Snakefile` | `results/tsv_summaries/dataset_counts.tsv` | [`study_overview.md`](docs/reference/study_overview.md), section 2 |

The files in these folders:

- `results/alignment_scores/` — per-(dataset, model, similarity, k) alignment
  scores with per-concept empirical and hypergeometric p-values, brain-model
  and model-model, and the relabelled scores in
  `relabelled_common_neighbours/` (see
  [`statistics.md`](docs/reference/statistics.md)).
- `results/spearman_alignment_scores/` — per-(dataset, model, similarity)
  Spearman alignment with its empirical p-value, one `_model_level` and one
  `_concept_level` TSV per configuration.
- `results/tsv_summaries/all_model_brain_alignment_scores.tsv`,
  `results/tsv_summaries/all_model_model_alignment_scores.tsv`,
  `results/tsv_summaries/all_spearman_alignment_scores.tsv` — combined summary tables
  across all configurations, in long format. The model-level test is
  `model_level_empirical_p_value` in the two alignment tables and
  `empirical_upper_tail_p_value` in the Spearman table. Their columns and which p-values are tests
  are described in [`statistics.md`](docs/reference/statistics.md).
- `results/tsv_summaries/summary_model_brain_alignment_scores.tsv`,
  `summary_model_model_alignment_scores.tsv`, `summary_spearman_alignment_scores.tsv` (and the
  `_language` / `_vision` versions of the brain-model and Spearman ones) — one row per
  configuration and stimulus type: median, minimum and maximum score (and enrichment) over the
  models, and the number of tests with p < 0.05 and with Benjamini-Hochberg q < 0.05.
- `results/tsv_summaries/regional_alignment_summary.tsv` — each brain region against the whole
  cortex: median enrichment, significant configurations and the share of configurations with
  higher regional enrichment.
- `results/tsv_summaries/model_size_within_family_spearman.tsv` — Spearman's ρ
  of the enrichment against parameter count within each model family, per
  dataset, similarity type and *k* (section 8 of
  [`statistics.md`](docs/reference/statistics.md)).
- `results/pictures/` — every plot and heatmap, as PNG and as vector PDF with the same name
  (drawn at their printed size), one subfolder per plot type:
  `alignment_heatmaps/`, `alignment_p_value_heatmaps/`,
  `alignment_lineplots/`, `concept_alignment_boxplots/`,
  `alignment_enrichment_lineplots/`,
  `concept_alignment_enrichment_boxplots/`,
  `spearman_alignment_lineplots/`, `concept_spearman_alignment_boxplots/`,
  `similarity_comparison_lineplots/`, `model_size_lineplots/`.
  What each figure shows and the conventions shared by all plots (model
  order, colours, asterisks, null intervals, axes) are in section 7 of
  [`statistics.md`](docs/reference/statistics.md).
- Region results: every brain-model output above (alignment scores, Spearman
  scores, the brain-model and Spearman summary tables, the plots except the
  heatmaps) also exists for the language and the visual region, with
  `_language` or `_vision` appended to the directory, table or plot-folder name
  (for example `results/alignment_scores_language/`,
  `results/tsv_summaries/all_model_brain_alignment_scores_vision.tsv`,
  `results/pictures/alignment_lineplots_language/`); the region ISC is in
  `results/language_mind/` and `results/vision_mind/` (see
  [`brain_regions.md`](docs/reference/brain_regions.md)).
- `results/mind/nature_stories/qc/textgrid_check.tsv` and
  `textgrid_check_unexplained_words.tsv` — the check that the Nature Stories
  transcripts match the word and phoneme timing of the fMRI release, built only
  by `snakemake --use-conda --cores 1 all_nature_stories_dataset` (see section 4
  of [`nature_stories_stimuli.md`](docs/reference/nature_stories_stimuli.md)).
- `results/tests/<test>/` — the tables of the additional tests, written only
  when a test is run (see the
  [additional-tests guide](docs/guides/additional_tests.md)).
