# 2026-12-11 — changes for users

> *Written with AI assistance (Claude Code). See [`docs/AI_USAGE.md`](../../AI_USAGE.md).*

- Shapes checks: enrichment and duration control without the Shapes units (new_feature, documentation)
- Shapes checks: how far the Shapes units sit from every other story (new_feature, documentation)
- Shapes ranks: scale explained (documentation)
- Shapes ranks: how the reference line is computed (documentation)
- Shapes figures: titles and labels (bugfix)
- Narratives dependency pictures in their own directory (refactor)
- Shapes checks: enrichment with and without the Shapes units in one plot (new_feature, documentation)
- Shapes enrichment plot: the drop written beside each arrow (new_feature, documentation)
- Narratives tasks instead of units in plots and documentation (bugfix, documentation)

---

## 10:30 — Shapes checks: enrichment and duration control without the Shapes units

Kind: new_feature, documentation

Two checks asked for by the supervisor, on Narratives without the two Shapes units, are now part of
the additional tests, so their numbers can be reproduced:

- The **Narratives dependency test** now reports the enrichment of the nearest-neighbour alignment
  (alignment divided by what chance gives) with and without the Shapes units. With 16 units chance
  alignment is higher than with 18, so enrichment is the fair way to compare them. Under Spearman
  similarity the median enrichment falls from 1.57 to 1.37 without Shapes, and 14 of the 24
  language models remain significant.
- The **duration and length test** now also runs on Narratives without the Shapes units. Its tables
  have a new `check` column: `without none` (all units) or `without shapes`. Without Shapes the
  brain-model RSA is already near zero, and neither duration nor length changes that.

Run them as before:

```bash
snakemake -s workflow/additional_tests/narratives_dependencies/Snakefile --use-conda --cores <N> --forceall
snakemake -s workflow/additional_tests/duration_length_controls/Snakefile --use-conda --cores <N> --forceall
```

Details: [additional-tests guide](../../guides/additional_tests.md), sections 2 and 3, and
[`statistics.md`](../../reference/statistics.md), section 8.

---

## 11:30 — Shapes checks: how far the Shapes units sit from every other story

Kind: new_feature, documentation

The Narratives dependency test now also shows, for the brain and for each of the 24 language
models, how similar each Shapes unit is to each of the other 16 stories, as a rank from 0 (the least
similar pair of stories) to 100 (the most similar):

- a heatmap per similarity type (`shapes_similarity_heatmap_<similarity_type>.png`), with two rows
  (physical, social) for the brain and for each model;
- a line plot per similarity type (`shapes_similarity_lineplot_<similarity_type>.png`), one panel
  per Shapes unit, one line per model (one colour per model family, darker for larger models), the
  brain in black, and reference lines showing how similar each story is, on average, to the other
  non-Shapes stories;
- the numbers behind them in `shapes_similarity_ranks.tsv`.

All are in `results/tests/narratives_dependencies/` and are built by the usual command of the test.
The physical version is far from every other story in both the brain and the models; the social
version is far in the brain but closer to a few stories in the models.

---

## 12:00 — Shapes ranks: scale explained

Kind: documentation

The documentation now explains the 0–100 scale of the Shapes figures: each value is the rank of a
pair of stories among all 153 pairs, from the least to the most similar, rescaled to 0–100. It is
not a rank among the 17 stories other than the Shapes unit, which would always put some story at the
top and so could not show that a Shapes unit is far from all of them. See
[`statistics.md`](../../reference/statistics.md), section 8.

---

## 12:20 — Shapes ranks: how the reference line is computed

Kind: documentation

The documentation now spells out the reference lines of the Shapes figures: for each story, its
pairs with the other non-Shapes stories are ranked together with all the other pairs, their ranks
are averaged, and for the models that average is then averaged over the 24 models. Similarity
values themselves are never averaged. Pairs with exactly the same similarity share the same rank.
See [`statistics.md`](../../reference/statistics.md), section 8.

---

## 13:50 — Shapes figures: titles and labels

Kind: bugfix

The Shapes heatmap and line plot have clearer titles and labels. The titles now read like the
other plots ("Concept-level ..."), the heatmap title says it is a heatmap, the value is called a
percentile rank (the pair's position among all 153 pairs on a 0–100 scale, not a rank), and the
Narratives stories are called tasks. The values shown are unchanged.

---

## 13:55 — Shapes checks: enrichment with and without the Shapes units in one plot

Kind: new_feature, documentation

The **Narratives dependency test** now also draws, for each similarity type,
`nearest_neighbour_enrichment_lineplot_<similarity_type>.png` in
`results/tests/narratives_dependencies/`. It looks like the main pipeline's enrichment line plot,
but shows two lines: the enrichment of each language model on all 18 stories (open circles) and
without the two Shapes stories (filled circles), with an arrow per model showing how much it drops.
The asterisks are the p- and q-values of the test without Shapes. The plain command of the test
builds it; the test's tables are unchanged. See
[`additional_tests.md`](../../guides/additional_tests.md), section 2.

---

## 14:00 — Narratives dependency pictures in their own directory

Kind: refactor

The pictures of the Narratives dependency test are now in
`results/tests/narratives_dependencies/pictures/`, in one folder per kind of plot:
`shapes_similarity_heatmaps/`, `shapes_similarity_lineplots/` and
`nearest_neighbour_enrichment_lineplots/`. The tables stay where they were. See
[`additional_tests.md`](../../guides/additional_tests.md), section 2.

---

## 14:32 — Shapes enrichment plot: the drop written beside each arrow

Kind: new_feature, documentation

The enrichment plot with and without the Shapes stories now writes in red, beside each model's arrow, how
much its enrichment changes when the Shapes stories are left out (for example −0.09). See
[`additional_tests.md`](../../guides/additional_tests.md), section 2.

---

## 15:00 — Narratives tasks instead of units

Kind: bugfix, documentation

The enrichment plot with and without the Shapes stories and the documentation of the Narratives
checks now call the Narratives stimuli tasks, the dataset's own name for them, instead of units.
The tables and settings still use `unit` in their column and key names; the documentation says so.
No number changed.
