# 2026-11-30 — changes for users

> *Written with AI assistance (Claude Code). See [`docs/AI_USAGE.md`](../../AI_USAGE.md).*

- The regional crossover test now also covers Nature Stories and NSD, and uses one bootstrap setting (new_feature, refactor, documentation)

---

## 10:10 — Regional crossover test on Nature Stories and NSD

Kind: new_feature, refactor, documentation

- Until now the test compared a brain region with the whole cortex on Narratives only. It now does
  the same on Nature Stories (language models, language region) and on NSD (vision models, visual
  region). New result files: `results/tests/regional_crossover/regional_crossover_nature_stories.tsv`
  and `regional_crossover_nsd_data.tsv`.
- Results: on neither dataset is the region clearly different from the whole cortex. Nature
  Stories has only 11 stories, so its uncertainty is large; on NSD the vision models are only just
  above chance in both.
- Every dataset now uses the same bootstrap: 2000 iterations and random seed 73, both set in
  `config/regional_crossover.yaml`. The alignment values do not change, but the bootstrap
  intervals of Caption Scene and Narratives shift slightly and no longer match the collaborator's
  original numbers exactly.
- Run it as before:
  `snakemake -s workflow/additional_tests/regional_crossover/Snakefile --use-conda --cores 1`.
  Details: `docs/reference/regional_crossover.md` and `docs/guides/additional_tests.md`, section 6.
