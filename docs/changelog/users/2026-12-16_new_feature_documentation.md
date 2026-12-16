# 2026-12-16 — changes for users

> *Written with AI assistance (Claude Code). See [`docs/AI_USAGE.md`](../../AI_USAGE.md).*

- The datasets can now be downloaded from inside the project (new feature, documentation)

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
