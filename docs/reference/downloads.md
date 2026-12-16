# How each dataset is downloaded

> *Written with AI assistance (Claude Code). See [`docs/AI_USAGE.md`](../AI_USAGE.md).*

What `workflow/dataset_download/Snakefile` does for each of the four
datasets, written from the code. All outputs go under `resources/datasets/`,
except the Narratives manifest, `resources/narratives_files.tsv`. How to run
it is in the [downloading guide](../guides/downloading_datasets.md).

| Dataset | Source | Download method |
|---|---|---|
| Caption Scene | SciDB (`download.scidb.cn`) | `wget` over a list of URLs, then `7zz` for `CSD.rar` |
| Narratives | DataLad, `https://datasets.datalad.org/labs/hasson/narratives` | `datalad install` + `datalad get` |
| Nature Stories | G-Node GIN, DOI `10.12751/g-node.t4wew2`; TextGrids from OpenNeuro `ds003020` | `wget` + `unzip` (whole archive); `aws s3 cp` |
| NSD | AWS S3, `s3://natural-scenes-dataset` (`us-east-2`) | `aws s3 sync` / `aws s3 cp`, `--no-sign-request` |

The rule `all_dataset_download` requests one marker per dataset
(`.fetch_complete` for Narratives, `.download_complete` for the others) and
the marker of the `CSD.rar` extraction. Every rule that runs a tool uses the
environment `envs/dataset_download_environment.yaml`.

## Narratives

Rules: `clone_narratives_dataset` → `make_narratives_manifest` (checkpoint) →
`fetch_from_narratives_manifest` (one job per file),
`copy_narratives_scan_exclude` and `copy_narratives_metadata` →
`all_narratives`.

1. `datalad install -r` clones the dataset (metadata only, about 0.9 GB)
   into `narratives_clone/narratives/` and writes the marker
   `narratives_clone/.clone_complete`.
2. `scripts/make_narratives_manifest.py` lists the files to fetch in
   `resources/narratives_files.tsv`:
   - the smoothed, cleaned BOLD runs
     `derivatives/afni-smooth/sub-*/func/*_bold.nii.gz`, chosen with the
     Narratives `subjects`, `tasks`, `run_tags`, `spaces`, `resolutions` and
     `descriptors` of `config/config.yaml`, plus the release task labels
     `narratives_release_tasks` of `config/dataset_download.yaml`
     (`milkyway`, `schema`);
   - all transcripts, `stimuli/transcripts/*_transcript.txt`.

   Each BOLD file is renamed after the story actually played, read from the
   `stim_file` column of its events file (`sub-*/func/*_events.tsv`, read in
   the clone, where git tracks it), rather than after the task label. This is
   why the release labels are needed on top of the task names of the main
   config: task `milkyway` becomes `milkywayoriginal`, `milkywaysynonyms` or
   `milkywayvodka`. The `schema` runs keep an empty name on purpose,
   `sub-XXX_task-_run-N_..._bold.nii.gz` (62 files): each run alternates two
   short videos with two audio stories (8 stories over 4 runs), so no single
   story describes it, and the empty name marks these runs as unusable as
   single-story runs. The pipeline excludes the schema stories. On the
   lab's clone the manifest lists 811 BOLD runs and 26 transcripts.
3. For each manifest entry, `datalad get` fetches the file, copies it into
   `narratives_dataset/` and `datalad drop` frees the clone again.
4. `copy_narratives_scan_exclude` copies the dataset authors' list of scans
   to leave out, `code/scan_exclude.json` of the clone (tracked in git, so no
   `datalad get` is needed), to the path of `narratives: scans_to_be_excluded`
   in `config/config.yaml`. Its clone marker is an `ancient()` input: the file
   is copied only when it is missing, because the pipeline reads it and a new
   copy would rerun its Narratives analyses.
5. `copy_narratives_metadata` copies three more parts of the release, all
   tracked in the clone's git, to the paths where the Shapes checks read them
   (`event_meta` and `participants_table` in `config/config.yaml`):
   - `code/event_meta.json`, the onset and duration of the story in every
     task, in volumes, which the release's own ISC code uses to crop the
     scans;
   - `participants.tsv`, the subjects' tasks and conditions (for the Shapes
     tasks, the order in which the animation and the two stories were
     presented);
   - the raw BOLD sidecars `sub-*/func/*_bold.json` (873 files, 5.2 MB), with
     the scanner, coil, sequence and repetition time of every scan; they keep
     their paths.

   The rule writes the marker `narratives_dataset/.bold_sidecars_copied` for
   the sidecars. It is a separate rule from `copy_narratives_scan_exclude`,
   so that a missing metadata file never rewrites `scan_exclude.json`.

## Caption Scene

Rule: `all_caption_scene`, running `scripts/download_caption_scene_dataset.sh`.

The script downloads every URL in `config/caption_scene_dataset_links.txt`
(29,350 SciDB links, share link `6v6NVb`; how the list was obtained is in the
[guide](../guides/downloading_datasets.md#5-files-not-produced-by-the-download)).
It saves each file under the path given by the URL's `path=` parameter,
inside `caption_scene_dataset/`. It skips files that already exist, retries up
to 20 times with increasing waits (SciDB rate-limits with HTTP 429), waits 5 s
between files, and records URLs that return HTTP 403 in
`caption_scene_dataset/forbidden_urls.txt`.

Rule `extract_caption_scene_csd` then extracts the run tables that the
pipeline reads, `V1/stimuli/CSD/sub-*/subject*_run*.txt` (1,600 files), from
the downloaded `V1/stimuli/CSD.rar` into the same folder, with `7zz x -aos`
from conda-forge's `7zip` (conda-forge's `unrar` package does not provide the
`unrar` command). `-aos` skips files that already exist, so an extracted copy
is left untouched. The archive is kept. The rule writes the marker
`caption_scene_dataset/.csd_extracted`.

## Nature Stories

Rules: `download_nature_stories_dataset` and `download_nature_story_stimuli`
→ `collect_nature_stories_download` → `all_nature_stories`.

- The "Nature Story Listening 3T fMRI Data" archive (Huth, de Heer, Deniz,
  Gong; 11 subjects) is downloaded from
  `https://doi.gin.g-node.org/10.12751/g-node.t4wew2/10.12751_g-node.t4wew2.zip`
  to `resources/datasets/10.12751_g-node.t4wew2.zip` and unzipped into
  `nature_stories_dataset/`. The zip is kept after extraction.
- The word-level TextGrids of the 11 stories are copied from the OpenNeuro
  bucket `s3://openneuro.org/ds003020/derivatives/TextGrids` into
  `nature_stories_dataset/stimuli/textgrids/`.

The archive's `responses/run_onsets.json` is downloaded as released; the
pipeline corrects its story boundaries (see
[`fmri_preprocessing.md`](fmri_preprocessing.md#corrected-nature-stories-story-boundaries)).

## NSD

Rules: `download_nsd_data_timeseries`, `download_nsd_data_transforms`,
`download_nsd_data_stimuli` → `collect_nsd_data_download` → `all_nsd_data`.

From the public bucket `s3://natural-scenes-dataset`, for subjects
`subj01`–`subj08`:

- `nsddata_timeseries/ppdata/subj*/func1pt8mm/timeseries/timeseries_session*_run*.nii.gz`
  and the matching `design/design_session*_run*.tsv`;
- `nsddata/ppdata/subj*/transforms/*`;
- `nsddata_stimuli/stimuli/nsd/nsd_stimuli.hdf5` and
  `nsddata/experiments/nsd/nsd_stim_info_merged.csv`.

Each rule checks afterwards that every subject has the expected files.

## Downloaded but not used

The pipeline reads only part of what is downloaded. Not read: NSD
`nsd_stim_info_merged.csv` (kept for a documented check of the overlap
between Caption Scene and NSD images), most of the Caption Scene links list
(betas, FreeSurfer, eye tracking, raw data, masks), and the parts of the
Nature Stories archive outside `responses/` and `mappers/` (audio, features,
source data).

## Changes

### 2026-12-16 12:30 — Page written

Written for the new download sub-project from the downloads reference of the
older download project in `LLMmind/public_datasets/`, with the new paths and
rule names. Changed from that version: the clone is in `narratives_clone/`
and the selected files directly in `narratives_dataset/`; the Narratives
filters come from `config/config.yaml` plus the two release task labels; the
copy of `scan_exclude.json` is made only when it is missing; one environment
for all rules; the URL list is in `config/`.
