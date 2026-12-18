# 2026-12-18 — changes for users

> *Written with AI assistance (Claude Code). See [`docs/AI_USAGE.md`](../../AI_USAGE.md).*

- NSD: the brain response to each image is now read 2.7 seconds later (new feature, documentation)
- Figures: smaller text (new feature, documentation)

---

## 10:54 — NSD: the brain response to each image is now read 2.7 seconds later

Kind: new feature, documentation

The blood-flow signal measured by fMRI peaks about 5–6 seconds after an image appears. Until now the
pipeline read the NSD signal in the first 4 seconds after each image, which mostly holds the
response to the images shown before it. It now reads the 4 seconds that start 2.7 seconds after the
image. The other datasets are unchanged.

- **All NSD model–brain results change**: alignment scores, p-values, Spearman scores, summary
  tables and figures. Numbers and figures taken from earlier NSD results must be updated.
- **The new results are not computed yet**: until the pipeline has been rerun, the NSD results and
  figures are still the old ones.
- The models' embeddings and the model–model comparisons do not change.
- The setting is `onset_shift_volumes`, under `nsd_data` in `config/config.yaml` (2 volumes of 1.33 s;
  0 gives the old behaviour). Changing it recomputes the NSD results, which takes about 14 hours.
- The NSD tables of the hemodynamic shift test still count from the image onset: their shift 2 is the
  new main window. Rerunning that test would overwrite them.

The reasons and the remaining limits are in `docs/reference/fmri_preprocessing.md`, "Limitation: the
hemodynamic delay".

---

## 11:55 — Figures: smaller text

Kind: new feature, documentation

The model names, family names, titles, axis labels and legends of every figure are now 5 pt instead
of 7 pt. The significance asterisks and change labels stay 4 pt. The figures are a little shorter.

The NSD figures are redrawn by the NSD rerun in progress. Redraw the others once that rerun has
finished: the main figures with the "redraw every plot" command in
`docs/guides/running_and_troubleshooting.md`, section 1, and the Shapes figures with:

```bash
snakemake -s workflow/additional_tests/shapes_checks/Snakefile --use-conda --cores 4 \
    --forcerun plot_shapes_similarity plot_nearest_neighbour_enrichment plot_shapes_isc_profile
```
