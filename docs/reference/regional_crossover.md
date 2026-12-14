# Regional crossover test: each model class in each brain region

> *Written with AI assistance (Claude Code). See [`docs/AI_USAGE.md`](../AI_USAGE.md).*

A collaborator asked whether the whole-cortex alignment of the language models on Caption Scene
comes from the language cortex or from the visual cortex. To answer it, they compared both model
classes with both brain regions, and compared the language models in the language region and in
the whole cortex of Narratives. The test runs the second comparison on every dataset with a single
stimulus type: Narratives, Nature Stories and NSD. This page describes what was computed, the
results, what has been checked and how far the results go. The collaborator ran it with two scripts
(`test_caption_scene.py`, `test_narratives.py`) that read the pipeline's nearest-neighbour files.
It is now an additional test outside the main pipeline, whose scripts follow the collaborator's
step by step; how to run it and its output tables are in the
[additional-tests guide](../guides/additional_tests.md), section 6.

## 1. The question

In the pipeline, every model is compared only with the region of its own modality: language models
with the language region, vision models with the visual region (see
[`brain_regions.md`](brain_regions.md), section 4; `mind_dir()` in `workflow/Snakefile` forbids the
other pairings). On Caption Scene the language models align better with the whole cortex than the
vision models do (median enrichment 1.09 vs 1.06, Spearman similarity, *k* = 125), but they are at
chance in the language region (1.001). The crossover adds the two missing pairings, to see where
that whole-cortex alignment comes from.

## 2. Method

Both scripts (and the test that reproduces them) use the files the pipeline already writes, under
Spearman similarity:

- brain neighbours: `results/{mind,language_mind,vision_mind}/{dataset}/isc_spearman_nearest_neighbours.parquet`;
- model neighbours: `results/{language,vision}_models/{dataset}/spearman_nearest_neighbours/*.parquet`.

The stored files hold each dataset's largest configured *k*. The test cuts them to every *k*
configured for the dataset (`number_of_neighbours` in `config/config.yaml`) and runs once per *k*:
5, 25 and 125 on Caption Scene and NSD (*n* = 1000 concepts each), 5 on Narratives (*n* = 18) and 3
on Nature Stories (*n* = 11). The two story datasets have a single *k*.

1. For each concept, count the neighbours that the model and the brain region share.
2. Divide by the chance expectation *k*²/(*n* − 1), giving the concept's enrichment. This is the
   exact expectation under the relabelling null; the pipeline's enrichment plots divide by its
   Monte Carlo estimate instead ([`statistics.md`](statistics.md), section 4).
3. Average over concepts, giving one enrichment per model and region.
4. Summarise each cell by the **median over models**.
5. Bootstrap over concepts: draw *n* concepts with replacement, recompute the cells and the
   contrasts, and take the 2.5th and 97.5th percentiles as a 95% interval. Every dataset uses the
   same 2000 iterations and seed 73 (`config/regional_crossover.yaml`). 2000 rather than 1000
   iterations, because each end of the interval then rests on 50 bootstrap values instead of 25;
   a run takes seconds either way. The collaborator used 2000 iterations and seed 20261109 on
   Caption Scene and 1000 iterations and seed 42 on Narratives, so the intervals below differ
   slightly from theirs (section 4).

On Caption Scene the four cells are:

| | Visual region (29 parcels) | Language region (17 parcels) |
|---|---|---|
| Vision models (14) | A | B |
| Language models (24) | C | D |

Two contrasts are tested: A − C (vision minus language models in the visual region) and the
interaction (A + D) − (B + C).

The other three datasets have one stimulus type, so only the models of that type can be compared,
and only with the region of that type: the 24 language models in the language region on
Narratives and Nature Stories, the 14 vision models in the visual region on NSD. The contrast is
region − whole cortex. These are not crossovers: the other model class, or the other region, is
missing (see [`study_overview.md`](study_overview.md), section 7, on cross-modality comparisons).

## 3. Results

From the test's runs of 2026-11-30 (largest *k*) and 2026-12-14 (smaller *k*), on the outputs of
the main run of 2026-11-25 (`results/tests/regional_crossover/`). The run of 2026-12-14 reproduced
the largest-*k* values of the earlier run exactly.

**Caption Scene** (Spearman similarity, *k* = 125, median over models):

| | Visual region | Language region |
|---|---|---|
| Vision models | A = 1.1453 | B = 1.0113 |
| Language models | C = 1.2078 | D = 1.0012 |

| Contrast | Value | 95% bootstrap interval |
|---|---|---|
| A − C | −0.0624 | [−0.0784, −0.0457] |
| (A + D) − (B + C) | −0.0725 | [−0.0924, −0.0542] |

- Both model classes are at chance in the language region.
- In the visual region the language models score higher than the vision models.
- **Language-model families in the visual region** (median over the family's models): BLOOMZ 1.222,
  Gemma 4 1.218, Gemma 3 1.206, Gemma 2 1.205, OpenLLaMA 1.205, Gemma 3n 1.185, Gemma 1.164. Six of
  the seven are above the best vision family, CLIP (1.180).
- **Vision-model families in the visual region:** the three base CLIP models (B/16, L/14, H/14) have
  a median of 1.180 and their ImageNet fine-tuned versions 1.145; each base model scores higher than
  its fine-tuned version, under all three similarity types. DINOv2 is the lowest family (1.125),
  although under Spearman RSA, which compares all concept pairs instead of the neighbours, its four
  models have the highest whole-cortex coefficients of the vision models (ρ = 0.009–0.015).

**Caption Scene at smaller *k*** (Spearman similarity, median over models):

| Cell or contrast | *k* = 5 | *k* = 25 | *k* = 125 |
|---|---|---|---|
| A: vision models, visual region | 1.6583 | 1.4458 | 1.1453 |
| B: vision models, language region | 0.9790 | 1.0054 | 1.0113 |
| C: language models, visual region | 1.4985 | 1.4625 | 1.2078 |
| D: language models, language region | 0.9191 | 0.9870 | 1.0012 |
| A − C [95% interval] | +0.1598 [−0.3996, +0.5799] | −0.0168 [−0.1023, +0.0584] | −0.0624 [−0.0784, −0.0457] |
| (A + D) − (B + C) [95% interval] | +0.0999 [−0.5994, +0.5594] | −0.0352 [−0.1487, +0.0672] | −0.0725 [−0.0924, −0.0542] |

- At every *k*, both model classes are higher in the visual region than in the language region,
  where they stay near chance.
- The difference between the two classes in the visual region depends on *k*. The language models
  score higher only at *k* = 125, where the interval of A − C excludes zero. At *k* = 25 the two
  classes are about equal (C − A = 0.017) and at *k* = 5 the vision models score higher; neither
  interval excludes zero, and at *k* = 5 the intervals are wide because the expected overlap is
  only about 0.025 neighbours per concept.
- **Families in the visual region at *k* = 25** (median over the family's models): language
  models BLOOMZ 1.501, OpenLLaMA 1.495, Gemma 3n 1.487, Gemma 4 1.481, Gemma 3 1.458, Gemma 1.416,
  Gemma 2 1.394; vision models fine-tuned CLIP 1.474, ViT ImageNet-21k 1.463, CLIP 1.435, DINOv2
  1.366. The two classes overlap.

**Region vs whole cortex** (Spearman similarity, median over models):

| Dataset | Models | Region | Whole cortex | Region − whole cortex | 95% bootstrap interval |
|---|---|---|---|---|---|
| Narratives (*k* = 5, *n* = 18) | 24 language | language 1.5489 | 1.5678 | −0.0189 | [−0.3027, +0.2456] |
| Nature Stories (*k* = 3, *n* = 11) | 24 language | language 1.3131 | 1.5152 | −0.2020 | [−0.6061, +0.1010] |
| NSD (*k* = 5, *n* = 1000) | 14 vision | visual 1.0390 | 0.9391 | +0.0999 | [−0.3197, +0.4995] |
| NSD (*k* = 25, *n* = 1000) | 14 vision | visual 1.0190 | 1.0094 | +0.0096 | [−0.0664, +0.1007] |
| NSD (*k* = 125, *n* = 1000) | 14 vision | visual 1.0140 | 1.0019 | +0.0121 | [−0.0010, +0.0245] |

No interval excludes zero.

## 4. What has been checked

- **Reproduced exactly** (2026-11-26): the collaborator's two scripts, run unchanged on the current
  pipeline outputs, and the additional test gave the same cells, family medians, Narratives values
  and bootstrap intervals to every printed decimal, when the test still used the collaborator's
  bootstrap settings and random streams. Since 2026-11-30 the test uses one setting for every
  dataset (section 2); its cells, family medians and Narratives values are unchanged, and only
  the interval bounds moved, by at most 0.02.
- Cells A and D also agree with the pipeline's own region results
  (`results/tsv_summaries/all_model_brain_alignment_scores_{vision,language}.tsv`): 1.1452 and
  1.0011 as medians of the pipeline's enrichment, which divides by the Monte Carlo null mean.
- The region and whole-cortex values of Narratives, Nature Stories and NSD equal, to every printed
  decimal, the medians over models of the pipeline's observed mean number of shared neighbours
  divided by its hypergeometric expectation
  (`results/tsv_summaries/all_model_brain_alignment_scores{,_language,_vision}.tsv`; 2026-11-30).
- The CLIP and DINOv2 comparisons were checked on the same tables, under all three similarity types
  (2026-11-26).
- The results were first reported in a summary written by Gemini, which is replaced by this page.

## 5. Interpretation and limits

- **Visual region.** Caption Scene shows the caption (0–3 s) and then the image it describes
  (6–9 s) inside one 12 s window ([`fmri_preprocessing.md`](fmri_preprocessing.md)). The
  collaborator reads C > A as a visual response to the on-screen text ("screen reading"). The
  captions are short (4–21 words, median 10), so their visual form varies little apart from length,
  while their content names the main objects and action of the scene; at *k* = 125 out of 999 the
  neighbourhoods are coarse, so this content could be enough. Neither reading has been tested; a
  baseline built from caption length alone would separate them.
- **Language region.** Both classes are at chance, but the language region is a group-level atlas
  region that misses part of each subject's language cortex ([`brain_regions.md`](brain_regions.md),
  section 5), so this null result is ambiguous.
- **Bootstrap intervals are probably too narrow.** The bootstrap treats concepts as independent,
  but a concept's score depends on its neighbours, which are other concepts. The intervals also
  ignore which models were chosen: several models are close relatives within a family. A
  permutation of the vision/language labels across the 38 models would test the class difference
  directly.
- **Enrichment is not comparable across datasets.** Its maximum is (*n* − 1)/*k*: 3.4 on Narratives
  (*n* = 18, *k* = 5), 3.3 on Nature Stories (*n* = 11, *k* = 3) and 8 on Caption Scene and NSD
  (*n* = 1000, *k* = 125). The Narratives value (1.55) therefore cannot be set against Caption
  Scene's (1.001). In concrete terms, on Narratives a story shares about 2.3 of its 5 nearest
  stories between brain and model, against 1.5 by chance.
- **Spoken stories, language region vs whole cortex.** The intervals span −0.30 to +0.25 on
  Narratives and −0.61 to +0.10 on Nature Stories: no difference is detected, which does not show
  the two are equal. Nature Stories has only 11 stories with *k* = 3, so its interval is the
  widest; there a story shares about 1.2 of its 3 nearest stories in the language region and 1.4
  in the whole cortex, against 0.9 by chance. With so few stories, the alignment may also reflect
  topic or length rather than language processing as such.
- **NSD, visual region vs whole cortex.** The vision models are barely above chance in the whole
  cortex (1.002) and slightly higher in the visual region (1.014); the interval of the difference
  just includes zero.
- **Model-level significance on Narratives depends on the similarity type.** In the pipeline's
  language-region results, 24 of 24 models are significant under Spearman and Pearson similarity
  and 21 under cosine (Benjamini-Hochberg q < 0.05; 2026-11-26).
- **Smaller claims.** The CLIP comparison rests on three pairs and one fine-tuning recipe, with no
  test, and the visual region holds early and higher visual cortex together, so it does not isolate
  low-level representations. The DINOv2 result shows that the two alignment measures rank the
  vision models differently; its Spearman coefficients are small. The family comparison is
  descriptive: models within a family are not independent.
- **The class difference depends on *k*.** The finding that the language models score higher
  than the vision models in the visual region holds only at *k* = 125; at *k* = 25 the two classes
  are about equal and at *k* = 5 no difference is detected (section 3). The higher enrichment of
  both classes in the visual region than in the language region holds at every *k*. No
  relabelling test of the cells against chance exists: values above 1 are descriptive.
- **Only Spearman similarity.** Whether the crossover holds under cosine and Pearson similarity
  is not known.

## Changes

### 2026-11-13 12:45 — page created from the collaborator's summary

This page replaces `docs/regional_test_summary.md`, a summary of the collaborator's analysis written
by Gemini. The results are kept, the method is described from the two scripts, the numbers were
recomputed from the pipeline's files, and the interpretation was revised: the summary presented the
screen-reading reading, the Narratives "redemption" and the CLIP fine-tuning effect as established,
and called the bootstrap intervals and the Narratives result robust. Two details were added or
corrected: the cells are medians over models of the concept means (the summary did not say so),
and the Caption Scene bootstrap used 2000 iterations (the summary said 1000).

### 2026-11-25 15:00 — "Spearman RSA" instead of "Spearman alignment"

Section 3 calls the global measure "Spearman RSA", the term used on the other reference pages
(see [`statistics.md`](statistics.md), section 6). Wording only.

### 2026-11-26 12:00 — analysis reproduced by an additional test

The analysis is now an additional test (`workflow/additional_tests/regional_crossover/`) whose two
scripts follow the collaborator's step by step; it and the collaborator's scripts, rerun unchanged,
give identical numbers. Section 3 now quotes the test's first run (2026-11-26) on the outputs of
the main run of 2026-11-25: the Caption Scene cells and contrasts moved in the fourth decimal (for
example A 1.1465 → 1.1453), because the model neighbours now come from the capped embeddings. The
bootstrap intervals are now checked; the lower bound of the Narratives interval is −0.3022, not
the −0.3211 quoted before, which had never been checked. Section 4 says what was reproduced; section 5 updates the Narratives
language-region significance (24 / 24 / 21 models instead of 24 / 20 / 18) and the DINOv2 Spearman
RSA range.

### 2026-11-27 13:40 — regional crossover test

The page title names the analysis the regional crossover test, like the other additional tests.

### 2026-11-30 10:10 — region vs whole cortex on Nature Stories and NSD, one bootstrap setting

The comparison of a region with the whole cortex, run until now on Narratives only, also runs on
Nature Stories (language models, language region) and NSD (vision models, visual region): section
2 describes it, section 3 gives the results and section 5 their limits. Every dataset now uses one
bootstrap setting, 2000 iterations and seed 73, instead of the collaborator's per-dataset values,
so the intervals of section 3 moved slightly (for example A − C [−0.0797, −0.0460] →
[−0.0784, −0.0457], Narratives [−0.3022, +0.2267] → [−0.3027, +0.2456]); the cells and the
enrichment values did not change. Section 4 says the exact reproduction of the collaborator's
intervals no longer holds, and records the check of the new values against the pipeline.

### 2026-12-14 16:05 — every neighbourhood size

The test ran only at the largest configured *k*. It now cuts the stored neighbour files to every
*k* of each dataset and writes one table per *k*. Section 2 describes this; section 3 adds the
Caption Scene cells, contrasts and visual-region family medians at *k* = 5 and 25, and NSD at
*k* = 5 and 25; the limit on "the largest *k*" in section 5 is replaced by what the smaller *k*
show: the language models score higher than the vision models in the visual region only at
*k* = 125. The largest-*k* values are unchanged.
