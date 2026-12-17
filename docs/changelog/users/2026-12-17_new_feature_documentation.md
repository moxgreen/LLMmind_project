# 2026-12-17 — changes for users

> *Written with AI assistance (Claude Code). See [`docs/AI_USAGE.md`](../../AI_USAGE.md).*

- The untrained-models test now repeats the random models, looks at the visual and language regions, and adds simple stimulus controls (new feature, documentation)
- Figures: model names equally spaced in every figure, legend on the right where it fits (new feature, documentation)
- Results of the untrained-models test (documentation)
- RSA plots: shorter label for the dashed null line (new feature, documentation)
- README: table of where each main-pipeline result is (documentation)

---

## 10:30 — The untrained-models test now repeats the random models, looks at the visual and language regions, and adds simple stimulus controls

Kind: new feature, documentation

The untrained-models test asks whether the Caption Scene alignment needs a trained model. It now
also answers three follow-up questions:

- **Is the random level stable?** Each model is now built with random weights five times (seeds
  0–4) instead of once.
- **Where in the brain?** Every model is tested in the whole cortex, in the visual parcels and in
  the language parcels (which include the auditory ones).
- **Can simple stimulus properties explain it?** Five properties are tested exactly like a model:
  the length of the English caption and of the Chinese caption the participants read, a
  16 × 16-pixel version of the image, its mean brightness, and its colour histogram.

Run it on node5, because the random models need the GPU:

```bash
snakemake -s workflow/additional_tests/untrained_models/Snakefile --use-conda --cores 1
```

The earlier embeddings with seed 0 are reused. The test step takes about 40 minutes. The results
are in `results/tests/untrained_models/model_level_untrained_models.tsv`, now with a `region`
column and one row per stimulus control. The settings are in `config/untrained_models.yaml`; see
`docs/guides/additional_tests.md`, section 9.

---

## 12:30 — Figures: model names equally spaced in every figure, legend on the right where it fits

Kind: new feature, documentation

- **Same spacing everywhere.** In every figure with models (or Narratives tasks) along the x-axis,
  the names are now 3.6 mm apart, so a figure is as wide as its number of models needs: Caption
  Scene, with 38 models, just fits the manuscript's text width (160 mm); the story datasets and
  NSD are narrower. Before, every figure was 190 mm wide, so the spacing differed from figure to
  figure.
- **Legend.** On the right of the plot when the figure still fits the text width (story datasets,
  NSD), below it otherwise (Caption Scene, the two Shapes line plots).
- **Smaller text at the data.** The significance asterisks and the change labels of the Shapes
  plot are 4 pt; all other text stays 7 pt.

To get the new figures, redraw them on node5 (the plot rules do not rerun by themselves):

```bash
snakemake --use-conda --cores 4 --rerun-triggers mtime params input code \
    --forcerun plot_alignment_heatmap plot_empirical_p_value_heatmap \
    plot_concept_alignment_boxplot plot_concept_alignment_enrichment_boxplot \
    plot_brain_model_alignment_lineplot plot_brain_model_alignment_enrichment_lineplot \
    plot_spearman_alignment plot_similarity_comparison_alignment_lineplot \
    plot_similarity_comparison_enrichment_lineplot plot_similarity_comparison_spearman_lineplot \
    plot_alignment_enrichment_model_size
snakemake -s workflow/additional_tests/shapes_checks/Snakefile --use-conda --cores 4 \
    --forcerun plot_shapes_similarity plot_nearest_neighbour_enrichment
```

The layout is described in `docs/reference/statistics.md`, section 7.

---

## 15:30 — Results of the untrained-models test

Kind: documentation

The results of the extended untrained-models test are in `docs/reference/statistics.md`,
section 8. In short: models with random weights stay well below their trained versions, but the
random language models reproduce about 70% of the trained models' alignment in the whole cortex
at *k* = 25 (seed 0 alone suggested about half); the random vision models stay close to chance.
Caption length and simple image properties do not explain it.

---

## 15:30 — Shorter label for the RSA null line

Kind: new feature, documentation

The dashed line of the RSA plots is now labelled "Null expectation (ρ = 0)" instead of "Null
expectation (no rank correlation)". The shorter label lets the legend of the Narratives and Nature
Stories RSA plots sit on the right, like in the other plots, so these figures are less tall. To get
the new plots, rerun the RSA plot rules with `--forcerun plot_spearman_alignment
plot_similarity_comparison_spearman_lineplot`.

---

## 16:43 — README: table of where each main-pipeline result is

Kind: documentation

The "Outputs" section of the README now starts with a table that gives, for each step of the main
pipeline, its Snakefile, the folders and tables it writes under `results/`, and the page that
explains its method and results. It works like the table at the top of the additional-tests guide.
