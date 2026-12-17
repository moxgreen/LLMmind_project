# 2026-12-17 — changes for users

> *Written with AI assistance (Claude Code). See [`docs/AI_USAGE.md`](../../AI_USAGE.md).*

- The untrained-models test now repeats the random models, looks at the visual and language regions, and adds simple stimulus controls (new feature, documentation)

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
