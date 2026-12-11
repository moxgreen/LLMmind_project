# 2026-12-11 — changes for users

> *Written with AI assistance (Claude Code). See [`docs/AI_USAGE.md`](../../AI_USAGE.md).*

- Shapes checks: enrichment and duration control without the Shapes units (new_feature, documentation)
- Shapes checks: how far the Shapes units sit from every other story (new_feature, documentation)
- Shapes ranks: scale explained (documentation)
- Shapes ranks: how the reference line is computed (documentation)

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
