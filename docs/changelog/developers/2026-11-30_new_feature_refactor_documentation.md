# 2026-11-30 — developer changelog

> *Written with AI assistance (Claude Code). See [`docs/AI_USAGE.md`](../../AI_USAGE.md).*

- Regional crossover test: region vs whole cortex on Nature Stories and NSD; one bootstrap setting for every dataset (new_feature, refactor, documentation)

---

## 10:10 — Regional crossover test: region vs whole cortex on every single-modality dataset

Kind: new_feature, refactor, documentation

- `workflow/additional_tests/regional_crossover/scripts/regional_crossover_narratives.py` renamed
  to `regional_crossover_region_vs_whole_cortex.py` and generalised: `--language_region` →
  `--region`; new `--percentiles` (2 floats); bootstrap with `np.random.default_rng(seed)` and
  `rng.integers(0, n, n)` (as the Caption Scene script) instead of
  `np.random.RandomState(seed).choice(n, n)`; output rows `region`, `whole cortex`,
  `region - whole cortex`.
- `regional_crossover_caption_scene.py`: new `--percentiles` option replacing the hard-coded
  `[2.5, 97.5]`.
- `Snakefile`: `SINGLE_MODALITY` maps every dataset of `config["datasets"]` whose `stimuli_dir`
  has one key to that stimulus type (narratives, nature_stories: language; nsd_data: vision).
  Rule `regional_crossover_narratives` replaced by `regional_crossover_region_vs_whole_cortex`
  (wildcard `{dataset}`, constrained to `SINGLE_MODALITY`; inputs
  `results/{type}_mind/{dataset}/`, `results/mind/{dataset}/` and the `{type}` model neighbours).
  `BOOTSTRAP` dict (iterations, seed, percentiles) passed as `params` to both rules.
  `all_regional_crossover` expands `regional_crossover_{dataset}.tsv` over `SINGLE_MODALITY`.
- `config/regional_crossover.yaml`: per-dataset `bootstrap:` block replaced by
  `bootstrap_iterations: 2000`, `bootstrap_seed: 73`, `bootstrap_percentiles: [2.5, 97.5]`.
- Effect: Caption Scene cells and family table byte-identical; Caption Scene contrast intervals
  and the Narratives interval change (A − C [−0.0797, −0.0460] → [−0.0784, −0.0457];
  (A + D) − (B + C) [−0.0935, −0.0530] → [−0.0924, −0.0542]; Narratives [−0.3022, +0.2267] →
  [−0.3027, +0.2456]). New: Nature Stories language region 1.3131, whole cortex 1.5152, difference
  −0.2020 [−0.6061, +0.1010]; NSD visual region 1.0140, whole cortex 1.0019, difference +0.0121
  [−0.0010, +0.0245].
- Documentation: `docs/reference/regional_crossover.md` (sections 1–5, Changes),
  `docs/guides/additional_tests.md` (section 6, Changes), `README.md` (index line),
  `docs/AI_USAGE.md`.

### Context

- Request: the crossover test covered only Caption Scene and Narratives; the developer chose to
  add the region-vs-whole-cortex comparison on Nature Stories and NSD from the existing files (no
  main-pipeline change), with a single number of bootstrap iterations (2000 chosen: 50 instead of
  25 draws beyond each percentile) and a seed in the test's configuration file (73, the
  developer's choice). Approved on 2026-11-30, also with TODO S9 and S10 still unapproved.
- Files changed: `config/regional_crossover.yaml`, the `Snakefile` and both scripts of
  `workflow/additional_tests/regional_crossover/`, and the documentation above.
- Verification: dry run, then a run on the frontend
  (`snakemake -s workflow/additional_tests/regional_crossover/Snakefile --use-conda --cores 4
  --forcerun regional_crossover_caption_scene`, 5 jobs). The previous outputs were compared with
  `diff`: only the bootstrap bounds changed. The region and whole-cortex values of the three
  datasets equal the medians over models of `observed_average_number_of_common_neighbours` /
  `hypergeom_expected_common_neighbours` from `results/tsv_summaries/all_model_brain_alignment_scores{,_language,_vision}.tsv`
  (Spearman, largest *k*) to every printed decimal.
