# 2026-12-16 — changes for users

> *Written with AI assistance (Claude Code). See [`docs/AI_USAGE.md`](../../AI_USAGE.md).*

- The datasets can now be downloaded from inside the project (new feature, documentation)
- Where to find the config keys for data stored elsewhere (documentation)
- Results of the hemodynamic shift test (documentation)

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
