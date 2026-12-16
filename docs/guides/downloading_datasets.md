# Downloading the datasets

> *Written with AI assistance (Claude Code). See [`docs/AI_USAGE.md`](../AI_USAGE.md).*

The download sub-project, `workflow/dataset_download/`, downloads the four
datasets from their public releases into `resources/datasets/`, where the
pipeline reads them. The [README](../../README.md#running-the-pipeline) gives
the order of the commands; what each rule downloads is in the
[downloads reference](../reference/downloads.md). This guide covers running
the download, keeping the data on another disk, restarting after a failure,
and how to avoid downloading again.

## 1. Running the download

From the project root, with the base environment active:

```bash
snakemake -s workflow/dataset_download/Snakefile --use-conda --cores 1 -n   # dry run
snakemake -s workflow/dataset_download/Snakefile --use-conda --cores 1      # all four datasets
snakemake -s workflow/dataset_download/Snakefile --use-conda --cores 1 all_narratives
snakemake -s workflow/dataset_download/Snakefile --use-conda --cores 1 all_caption_scene
snakemake -s workflow/dataset_download/Snakefile --use-conda --cores 1 all_nature_stories
snakemake -s workflow/dataset_download/Snakefile --use-conda --cores 1 all_nsd_data
```

`workflow/Snakefile` does not include this Snakefile, so a run of the
pipeline never downloads anything. All rules use one conda environment,
`workflow/dataset_download/envs/dataset_download_environment.yaml` (DataLad,
git-annex, AWS CLI, wget, unzip, 7zip, pandas). Internet access is needed; no
credentials. Before using NSD, fill in its Data Access Agreement (see the
README, "Input data").

Sizes on disk of the lab's copy: Caption Scene about 441 GB, Narratives about
143 GB, Nature Stories about 29 GB plus its 30 GB zip, NSD about 448 GB.

Downloaded archives (the Nature Stories zip, the Caption Scene `CSD.rar`) are
never deleted after extraction: the original download files stay on disk.

## 2. Keeping the data on another disk

The download writes to `resources/datasets/` and the pipeline reads from it,
so the location is set with a symbolic link, not with a config key. Create the
link before downloading:

- all datasets on one disk: make `resources/datasets` itself a link, for
  example `ln -s /data/llmmind_datasets resources/datasets`;
- datasets on different disks: keep `resources/datasets/` as a directory and
  link each dataset directory inside it, for example
  `ln -s /disk2/nsd resources/datasets/nsd_data_dataset`. The Narratives
  clone, `narratives_clone/`, is one more directory that can be linked.

The target must be writable: the pipeline writes some files of its own into
the dataset directories (for example `excluded_stimuli.txt`, `.stimuli_ready`
and the renamed transcripts of Narratives).

In this lab the data are in cold storage, under
`/mnt/molilab_cold_bak/LLMmind/downloaded_datasets/`, and
`resources/datasets/` holds one link per directory:

| Link in `resources/datasets/` | Directory in cold storage |
|---|---|
| `caption_scene_dataset` | `caption_scene_dataset/` |
| `narratives_dataset` | `narratives_dataset/dataset/` |
| `narratives_clone` | `narratives_dataset/cloned_dataset/` |
| `nature_stories_dataset` | `nature_stories_dataset/` |
| `nsd_data_dataset` | `nsd_data_dataset/` |

Every link points to cold storage directly. The Nature Stories zip
of the lab's copy is at the root of the cold-storage directory, not under
`resources/datasets/`; a new download puts it at
`resources/datasets/10.12751_g-node.t4wew2.zip`.

### Data downloaded elsewhere

Data that were not downloaded by the download sub-project can be linked into
`resources/datasets/` in the same way. Alternatively, set the pipeline's input
paths in `config/config.yaml` to the downloaded files:

| Dataset | Keys in `config/config.yaml` |
|---|---|
| Caption Scene | `caption_scene: bold_glob`, `t1w_pattern`, `run_tables_dir`, `image_caption_table`, `stimuli_dir: vision` |
| Narratives | `narratives: bold_pattern`, `scans_to_be_excluded`, `transcripts_dir`; `event_meta`, `participants_table` and `bold_sidecar_pattern` are read only by the Shapes checks |
| Nature Stories | `nature_stories: responses_dir`, `mappers_dir`, `archive_run_onsets`, `textgrids_dir`; `features_matrix` and `english1000` are read only by the TextGrid check (`check_nature_stories_textgrids`) |
| NSD | `nsd_data: dataset_dir` (the design files, time series and transforms are found inside it), `stimuli_hdf5` |

The download sub-project does not read these keys: it always writes to
`resources/datasets/`. The other dataset keys (`stimuli_dir: language`, NSD's
`stimuli_dir: vision`, `excluded_stimuli`, `stimuli_ready`, Nature Stories'
`run_onsets`) are files the workflow writes, also under `resources/datasets/`
by default, so that directory must stay writable. Some input files need an
extra step when the data are downloaded by hand; they are listed in the
[README](../../README.md#input-files-that-are-not-plain-downloads).

## 3. Running without downloading again

With the data complete, a run downloads nothing, but always start with the
dry run. Snakemake deletes a job's outputs before running it, so a rule that
runs again downloads its data again, and the newer files make the pipeline
rerun everything that reads them (a clean run of the pipeline takes about
33 h). Therefore:

- never use `--forceall` or `--forcerun` on this Snakefile, and never
  `--touch` a job whose outputs are downloaded data;
- after editing a rule of this Snakefile, check the dry run. A rule whose
  `shell:` text, params or environment changed since it last ran is listed
  again; if its data are complete, clear its record with
  `snakemake -s workflow/dataset_download/Snakefile --cleanup-metadata <output files>`
  instead of running it.

`scan_exclude.json`, which the pipeline reads, is copied from the clone only
when it is missing (the clone marker is an `ancient()` input), because a new
copy would rerun the pipeline's Narratives analyses. A rerun of
`copy_narratives_metadata` is harmless: only the Shapes checks read its files,
and they take seconds.

## 4. Restarting after a failure

Run the same command again; what is already complete is kept:

- Narratives: one job per file, so only the files still missing are fetched.
- Caption Scene: the download script skips files that already exist and are
  not empty, downloads into a `.part` file that is renamed when complete, and
  retries up to 20 times with increasing waits (SciDB answers HTTP 429 when
  asked too often). URLs refused with HTTP 403 are skipped and listed in
  `caption_scene_dataset/forbidden_urls.txt`; in the lab's copy these are 320
  FreeSurfer files, none of them read by the pipeline.
- NSD: `aws s3 sync` copies only the files that are missing or changed.
- The extraction of `CSD.rar` skips files that already exist (`7zz -aos`).

## 5. Files not produced by the download

| File | Dataset | How it was obtained |
|---|---|---|
| `V1/stimuli/COCO_CN/Translated_Image_Caption_pairs.tsv` | Caption Scene | the English translation of the image captions (columns `image_id`, `chinese_caption`, `checked_english_caption`); the release has only the Chinese captions, `Image_caption_pairs.tsv`. They are not in any public release and were requested directly from the dataset authors. Put the file in place by hand before running the pipeline |
| `config/caption_scene_dataset_links.txt` | Caption Scene | the list of 29,350 download URLs that `all_caption_scene` reads, tracked in git. Obtained from the dataset page on SciDB by choosing to download all the files, which gives the URL of every file |

## Leftover outputs from older versions

- `narratives_dataset/sub-*/func/*_events.tsv` (811 files): copies of the
  Narratives events files, identical to those in the clone. The manifest no
  longer lists them and nothing reads them; they can be deleted.

## Changes

### 2026-12-16 12:30 — Guide written

Written for the new download sub-project, from the running guide of the older
download project in `LLMmind/public_datasets/`, with the new paths and rule
names. New: keeping the data on another disk with links instead of a config
key, the lab's links, restarting after a failure, and the rule that
downloaded archives are never deleted.

### 2026-12-16 13:00 — Config keys for data downloaded elsewhere

Section 2 has a new subsection, "Data downloaded elsewhere", with the table of
the `config/config.yaml` input keys of each dataset and the keys of the files
the workflow writes. The table was in the README, which should not hold
configuration details; the README now links here.

### 2026-12-16 17:15 — Lab links point to cold storage directly

The four dataset links of `resources/datasets/` used to reach cold storage
through the older download project in `LLMmind/public_datasets/`; they now
point to `/mnt/molilab_cold_bak/LLMmind/downloaded_datasets/` directly, like
`narratives_clone`, so the lab's data no longer depend on that project.
