# 2026-12-16 — changes for users

> *Written with AI assistance (Claude Code). See [`docs/AI_USAGE.md`](../../AI_USAGE.md).*

- The datasets can now be downloaded from inside the project (new feature, documentation)
- Where to find the config keys for data stored elsewhere (documentation)
- Results of the hemodynamic shift test (documentation)
- The hemodynamic shift test also covers Caption Scene (new feature, documentation)
- Median enrichment and a regional summary in the summary tables (new feature, documentation)

---

## 12:30 — The datasets can now be downloaded from inside the project

Kind: new feature, documentation

The project now has its own download step, `workflow/dataset_download/`. It downloads the four
datasets from their public releases into `resources/datasets/`, where the pipeline reads them.
Until now this was done by a separate project outside this repository.

It is not part of the pipeline, so a run of the pipeline never downloads anything. Run it first:

```bash
snakemake -s workflow/dataset_download/Snakefile --use-conda --cores 1
```

then put the English Caption Scene captions in place by hand (they are in no public release), then
run the pipeline as before. The README shows how to do both with one command.

To keep the data on another disk, make `resources/datasets` (or one dataset folder inside it) a
link to that disk. Downloaded archives are never deleted after they are extracted. Never force
the download rules: they would download everything again and rerun the whole pipeline.

Nothing changes for the data already downloaded in the lab, and the pipeline does not rerun. The
README now also lists the licence of each dataset. Details: the
[downloading guide](../../guides/downloading_datasets.md) and the
[downloads reference](../../reference/downloads.md).

---

## 13:00 — Where to find the config keys for data stored elsewhere

Kind: documentation

If your data are not under `resources/datasets/`, the list of the `config/config.yaml` keys that
point the pipeline to them is now in the
[downloading guide](../../guides/downloading_datasets.md#data-downloaded-elsewhere), section 2,
instead of the README. The README links to it. The README's description of the `docs/guides/`
folder now also mentions the download and additional-tests guides.

---

## 17:30 — Results of the hemodynamic shift test

Kind: documentation

The hemodynamic shift test has run on NSD. Its results are now in
`docs/reference/fmri_preprocessing.md`, "Limitation: the hemodynamic delay". With the main
pipeline's window the NSD alignment is at chance. Starting the window 1 or 2 volumes later
(1.3 or 2.7 s) raises it for every model, up to about twice chance, and it falls back at 3 and 4
volumes. The test gives no p-values.

In the lab, the dataset folders are now linked straight to cold storage instead of through the
older download project `public_datasets`; nothing changes for the pipeline.

---

## 18:30 — The hemodynamic shift test also covers Caption Scene

Kind: new feature, documentation

The hemodynamic shift test now also recomputes the Caption Scene alignment with the windows
starting 1 or 2 volumes (2 or 4 s) later, for both the language and the vision models. A shift of 3
volumes was considered but would run past the end of most runs. The NSD shifts stay 1 to 4 volumes
(1.3 to 5.3 s); `config/hemodynamic_shift.yaml` now has one list of shifts per dataset.

The NSD results keep their numbers but have new file names:
`results/tests/hemodynamic_shift/nsd_data_vision_model_level_hemodynamic_shift.tsv` and
`nsd_data_vision_summary_hemodynamic_shift.tsv`. The Caption Scene results will be
`caption_scene_vision_...` and `caption_scene_language_...`. The Caption Scene part needs its own
parcel extraction, about half a day on node5:

```bash
snakemake -s workflow/additional_tests/hemodynamic_shift/Snakefile --use-conda --cores 4
```

---

## 18:15 — Median enrichment and a regional summary in the summary tables

Kind: new feature, documentation

- The summary tables of nearest-neighbour alignment
  (`results/tsv_summaries/summary_model_brain_alignment_scores*.tsv` and
  `summary_model_model_alignment_scores.tsv`) now also give the median, minimum and maximum
  enrichment over the models of each configuration.
- New table `results/tsv_summaries/regional_alignment_summary.tsv`: for each dataset and model
  class, the language or visual region against the whole cortex, with the median enrichment, the
  number of significant configurations in each and the share of configurations where the region
  gives the higher enrichment. It is the table of the article's regional comparison.
- Both are built by the main workflow (`snakemake --use-conda --cores <N>`).
