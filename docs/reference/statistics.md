# Statistics: alignment scores, null distributions, tests and figures

> *Written with AI assistance (Claude Code). See [`docs/AI_USAGE.md`](../AI_USAGE.md).*

This page describes how the workflow measures brain-model and model-model alignment, how it tests
it, and what the figures show. It is written from the code (`workflow/libraries/` and the
`llm_mind_alignment/`, `llm_llm_alignment/`, `spearman_alignment/` and `visualisation/`
scripts). Use it as the source for the methods section.

Notation: *n* concepts (stimuli) per dataset, *k* nearest neighbours, *N* relabellings
(`number_of_relabellings` in `config/config.yaml`, 10,000), random seed `random_seed` (37).

## 1. Alignment score

For each concept, both representations (the brain's ISC vectors and a model's embeddings, or two
models' embeddings) give a set of *k* nearest neighbours among the other *n* − 1 concepts, under
one similarity type (cosine, Pearson or Spearman). The concept's **alignment score** is the number
of neighbours the two sets share, divided by *k*, so it lies in [0, 1]
(`compute_alignment.compute_alignment_scores()`). The **model-level alignment score** is the mean
over concepts.

**Similarity types** (`workflow/libraries/compute_similarity.py`). Each vector is normalised, and
the similarity of two concepts is the dot product of their normalised vectors:

- **cosine:** L2 normalisation, so the similarity is the cosine of the angle between the vectors;
- **Pearson:** centring on the vector's mean, then L2 normalisation, so the similarity is Pearson's
  r between the two vectors' values;
- **Spearman:** ranks (ties share their average rank), then centring and L2 normalisation, so the
  similarity is Spearman's ρ.

A brain vector holds a concept's 200 parcel ISC values (17 or 29 in a region), a model vector its
embedding. Model vectors are capped before normalisation; brain vectors are not
([`model_embeddings.md`](model_embeddings.md), section 5).

**Neighbours.** A concept's *k* nearest neighbours are the *k* other concepts with the highest
similarity. No step builds or stores a full concept × concept similarity matrix: similarity is
computed in blocks and immediately reduced to each concept's top-ranked neighbours, up to the
largest *k* configured for the dataset (`compute_nearest_neighbours.compute_blockwise_topk_from_embeddings()`).
Ties at the *k*-th position are broken by the order NumPy's `argpartition` returns: deterministic,
but not by a stated rule.

## 2. Relabelling null

The null hypothesis is that the two representations are unrelated beyond chance. It is built by
permuting the concept labels of one side:

- **LLM-brain:** the brain side stays fixed and the model's labels are permuted. **LLM-LLM:** the
  first model stays fixed and the second model's labels are permuted.
- In shuffle *i*, concept *c* receives the neighbour set of concept π(*c*), with every neighbour
  renamed through the same permutation π (`compute_nearest_neighbours.relabel_nearest_neighbours()`).
  The neighbourhood structure of the permuted side is therefore preserved; only its link to the
  concept labels is broken.
- One permutation per shuffle is reused for every *k*
  (`compute_relabelled_alignment.compute_relabelled_common_neighbours_for_all_k()`).
- **Random stream:** every null (alignment score, enrichment, Spearman) draws its *N*
  permutations in sequence from one `numpy.random.default_rng(random_seed)` stream
  (`compute_relabelled_alignment.compute_relabelled_common_neighbours_for_all_k()` and the
  Spearman script). Every test only draws `permutation(n)`, so the alignment and Spearman tests of
  a dataset use exactly the same permutations, and all models share them on purpose (a paired
  design). A replication run only needs a different seed.

## 3. Tests of the alignment score

All tests are one-sided (upper tail): they ask whether the alignment is larger than chance.

| Test | Level | Statistic | p-value | Output column |
|---|---|---|---|---|
| Empirical | concept | the concept's alignment score | (*b* + 1)/(*N* + 1), *b* = number of relabellings whose score for that concept is ≥ the observed one | `empirical_upper_tail_p_value` (per-concept TSV) |
| Hypergeometric | concept | the concept's number of common neighbours *x* | P(*X* ≥ *x*), *X* ~ Hypergeometric(population *n* − 1, *k* successes, *k* draws) | `hypergeometric_upper_tail_p_value` (per-concept TSV) |
| Empirical | model | the mean alignment score over concepts | (*b* + 1)/(*N* + 1), *b* = number of relabellings whose mean score is ≥ the observed mean, ties included | `model_level_empirical_p_value` (summary TSVs) |

The (*b* + 1)/(*N* + 1) form (`compute_statistics.empirical_upper_tail_p_value()`) counts the
observed value as one draw of the null, so a p-value is never 0; with *N* = 10,000 the smallest
possible value is about 1 × 10⁻⁴.

**Ties in the model-level test.** The null of the alignment score is discrete (every concept
score is a multiple of 1/*k*), so with few concepts many relabellings reach exactly the observed
mean, and they count towards *b*. `aggregate_alignment_scores.compute_model_level_empirical_p_value()`
therefore compares the integer sums of common neighbours over concepts, which is the same test as
comparing the means (both sides have the same concepts) but counts ties exactly. The concept-level
test compares identically computed values and counts ties as well.

The **hypergeometric expectation** of every concept's alignment score is *k*/(*n* − 1): two random
*k*-subsets of *n* − 1 concepts share *k*²/(*n* − 1) elements on average. It is the dashed
reference line of the alignment-score line plot and concept boxplot, and the subtitle of the
alignment heatmap.

**The model-level test is `model_level_empirical_p_value`.** The six statistics
`{mean,median,min}_{empirical,hypergeom}_p_value_across_concepts` in
`results/tsv_summaries/all_model_brain_alignment_scores.tsv` and `results/tsv_summaries/all_model_model_alignment_scores.tsv`
are descriptive summaries of the per-concept p-values, **not tests**: a mean or median of
p-values has no calibrated interpretation, and the minimum is the best concept's uncorrected
p-value. They are kept on purpose (decision of 2026-09-30) but must not be reported as model-level
p-values.

**Where the results are written.** The per-concept p-values are in the per-configuration TSVs
under `results/alignment_scores/`; the model-level p-value is computed from them and written only
to the summary tables. The relabelled scores are kept as one all-*k* file per configuration in
`results/alignment_scores/relabelled_common_neighbours/`: the relabelled number of common
neighbours for every relabelling, concept and *k*. In
`results/tsv_summaries/all_model_model_alignment_scores.tsv` the `model`/`stimuli_type` pair of
the brain-model table becomes `model_1 | stimuli_type_1 | model_2 | stimuli_type_2`, each pair
once, with `model_1` earlier than `model_2` in the `models:` order of the config.

## 4. Enrichment

The enrichment plots (`compute_alignment_enrichment.compute_model_alignment_enrichment()`)
express alignment relative to the relabelling null of the same model:

- **expected score** = mean relabelled alignment score over every relabelling and every concept;
- **concept-level enrichment** = observed score / expected score;
- **model-level enrichment** = mean observed score / expected score, which is exactly the mean of
  the concept-level enrichments, since both use the same expected score;
- **model-level null SD** = SD over relabellings of the mean relabelled score, divided by the
  expected score.

Enrichment = 1 means chance-level alignment.

## 5. Multiple testing

Benjamini-Hochberg q-values are computed in the plotting scripts
(`compute_statistics.benjamini_hochberg()`). **Rule: one Benjamini-Hochberg family per
(dataset, similarity type, *k*, statistic); brain-model and model-model tests are corrected
separately.** The families are:

| Family | Members | Used by |
|---|---|---|
| Brain-model alignment | `model_level_empirical_p_value` of every model, for one (dataset, similarity, *k*) | the alignment line plot, the concept boxplot, both enrichment plots and the brain row/column of the p-value heatmap (`compute_statistics.model_level_significance()`), so their asterisks agree |
| Model-model alignment | `model_level_empirical_p_value` of every model pair, for one (dataset, similarity, *k*) | the model-model cells of the p-value heatmap |
| Spearman | model-level Spearman p-value of every model, for one (dataset, similarity) | the two Spearman plots |

There is no correction across *k* values, datasets or similarity types: the *k* values are a
sensitivity analysis, and each configuration is reported on its own. The `all_*.tsv` summary
tables contain the uncorrected p-values only. The `summary_*.tsv` tables, written by the
`summarise_alignment_scores` rule, apply these same families: for each family they count the
tests with p < 0.05 and q < 0.05, split by stimulus type (stimulus-type combination for model
pairs), so their counts agree with the plots' asterisks. The per-concept p-values are not corrected and not shown as asterisks.

The region analyses (language and visual region, see [`brain_regions.md`](brain_regions.md)) form
families of their own: a region's brain-model and Spearman families hold only the models of its
modality.

## 6. Spearman RSA (global alignment)

`spearman_alignment/scripts/compute_spearman_alignment_with_empirical_p_value.py` compares the
full similarity structure instead of the neighbour sets. This is a representational similarity
analysis (RSA) with Spearman's ρ as the second-order statistic; the code and output names call it
"Spearman alignment" (`spearman_alignment`, `all_spearman_alignment_scores.tsv`). It is distinct
from the **Spearman similarity** type of section 1, which compares two stimuli within one space.

- **model level:** Spearman's ρ between the brain's and the model's pairwise concept
  similarities (the upper triangle of the two *n* × *n* similarity matrices);
- **concept level:** for each concept, Spearman's ρ between its similarities to the other
  *n* − 1 concepts in the brain and in the model;
- **null:** the model's concept labels are permuted *N* times, with all permutations drawn from
  one `default_rng(random_seed)` stream, and ρ is recomputed;
- **p-value:** upper tail, (*b* + 1)/(*N* + 1) as in section 3;
- **null mean and null SD:** the mean and SD of the *N* relabelled model-level coefficients
  (`empirical_null_mean_spearman_coefficient`,
  `empirical_null_standard_deviation_spearman_coefficient`).

The expectation of this null is exactly ρ = 0, at both levels. `rank_and_normalize()` centres the
ranks, so their mean is 0. A permutation of the concepts sends every pair (i, j) to a uniformly
random pair of distinct concepts, so the expected relabelled rank of every pair is the mean rank,
0, and so is the expected ρ. At concept level, the relabelled row of a concept is a random
permutation of the centred ranks of another row, with expectation 0 again. The stored null means
agree within the Monte Carlo error of *N* = 10,000 relabellings (SD/√*N*): over all datasets,
similarity types and models, |null mean| ≤ 3.4e-4 for Caption Scene, ≤ 1.2e-4 for NSD and
≤ 3.7e-3 for Narratives and Nature Stories, whose null SD is about 0.15.

It runs once per similarity type, so with the `spearman` similarity it is a Spearman correlation
between two Spearman similarity structures: the first compares stimuli, the second compares the
brain's and the model's similarity structures.

## 7. What the figures show

| Figure | Point or box | Error bar | Grey reference |
|---|---|---|---|
| Model-level alignment line plot | mean alignment score over concepts | standard error of that mean across concepts (SD/√*n*) | dashed line at the hypergeometric expectation *k*/(*n* − 1) |
| Concept-level alignment boxplot | one point per concept, boxplot per model | none | dashed line at *k*/(*n* − 1) |
| Model-level enrichment line plot | model-level enrichment | that model's null SD | dashed line at enrichment = 1 |
| Concept-level enrichment boxplot | one point per concept, boxplot per model | none | dashed line at enrichment = 1 |
| Model-level Spearman line plot | model-level ρ, and a grey dash at that model's computed null mean | that model's null SD | dashed line at ρ = 0, the exact null expectation (section 6) |
| Concept-level Spearman boxplot | one point per concept, boxplot per model | none | dashed line at ρ = 0, the exact null expectation (section 6) |
| Model-size line plot | model-level enrichment of each model at its parameter count, one line per family | none | dashed line at enrichment = 1 |
| Similarity-comparison line plots (alignment, enrichment, Spearman) | the value of the matching model-level line plot, one series per similarity type | as in that line plot (SE or null SD) | as in that line plot |
| Alignment heatmap | mean alignment score of each pair; the diagonal is blank | — | — |
| p-value heatmap | −log10 of each pair's model-level empirical p-value; the diagonal is blank | — | — |

Conventions:

- **What the error bars mean differs between plots.** In the alignment line plot, the bar is the
  standard error of the plotted mean, an uncertainty of the value. In the model-level enrichment
  and Spearman plots, the bar is the model's null SD drawn around the observed value (the y-label
  reads "± null SD"): it shows how wide chance variation is for that model, but the null
  distribution is centred on chance (enrichment = 1, ρ = 0), not on the observed value, so the bar
  is not a confidence interval and whether it reaches the reference line is not a significance
  test. The model-level Spearman line plot also marks each model's computed null mean with a grey
  dash (legend "Relabelling null mean"), which lies on the line at ρ = 0.
- **Significance is carried by asterisks:** in the model plots, black asterisks give the
  uncorrected model-level empirical p-value and blue asterisks below them the Benjamini-Hochberg
  q-value (`*` < 0.05, `**` < 0.01, `***` < 0.001); in the p-value heatmap, the asterisks give the
  q-value. Section 5 lists the families.
- The concept-level enrichment and Spearman boxplots draw no error bars, to stay readable.
- **Similarity-comparison line plots** (`results/pictures/similarity_comparison_lineplots/`,
  `plot_similarity_comparison_lineplot.py`) put the cosine, Pearson and Spearman versions of a
  model-level line plot into one figure: one per dataset and *k* for the alignment score and the
  enrichment, one per dataset for the Spearman RSA. Each similarity type is one series in its
  own colour (`SIMILARITY_TYPE_COLOURS`: Okabe-Ito blue `#0072B2` for cosine, reddish purple
  `#CC79A7` for Pearson, sky blue `#56B4E9` for Spearman), joined by a thin line, with half-transparent
  error bars. The series sit at the same x positions, so points may overlap. They have no
  asterisks, because each series belongs to a different Benjamini-Hochberg family, and the title
  names no similarity type.
- **Model-size line plots** (`results/pictures/model_size_lineplots/`,
  `plot_alignment_enrichment_model_size.py`, whole cortex only) show the model-level enrichment
  against `parameters_millions` (log10 x-axis), one figure per dataset, similarity type and *k*,
  with every model of the dataset (on Caption Scene both stimulus types). They break several of the
  shared conventions below: each family has its own colour (matplotlib `tab20`, fixed per family
  across figures) and its models are joined in order of size; the marker gives the stimulus type
  (circle language, square vision); every point is labelled with its model name; the legend sits
  outside the axes, on the right; the symlog enrichment axis is fitted by matplotlib to the points
  and the line at 1. They carry no error bars and no asterisks. The enrichment is computed from
  `all_model_brain_alignment_scores.tsv` as `observed_average_alignment_score` /
  `empirical_null_mean_alignment_score`, which matches `compute_alignment_enrichment()` to a
  relative 1.2 × 10⁻⁶ (checked on all 24 configurations, 2026-11-26).

Layout, shared by all plots (constants and helpers in `libraries/visualisation_utils.py`):

- **Titles and labels.** Titles read `<level> <quantity>` (for example "Model-level brain-model
  alignment enrichment"), with `dataset: …, similarity: …, neighbours: …` on the second line.
  Y-axis labels read `<quantity> ± <error>`, or just `<quantity>` when the plot has no error bars.
- **Legend.** Inside the plot, in its top-left corner; the top quarter of the y-range is left
  empty so the legend never hides data. The heatmaps are the exception: their only legend (the
  stimulus-type colours) sits in the figure's bottom-left corner. Concept names are never listed.
- **Model order.** The same in every plot: model family (alphabetical), then number of parameters
  (`parameters_millions` in `config/config.yaml`), then model name, then stimulus type
  (`model_sort_key()` in `libraries/manage_model_metadata.py`). The order of the `models:` block
  does not matter. In the heatmaps the brain comes after all models. Every non-heatmap plot draws
  dashed vertical lines between model families.
- **Colours.** Model names show the model only (`clip_b`, not `clip_b-vision`), coloured by
  stimulus type: dark orange (`#A84800`) for language, dark green (`#007A5A`) for vision, black
  for the brain (`STIMULI_TYPE_COLOURS`), on both axes of the heatmaps. In the model-level line
  plots the points take the same colour, as circles (language) or squares (vision). Boxes are not
  coloured. Concept-level plots give each concept the same colour for every model in the plot.
- **Colour-vision deficiency.** The stimulus-type pair passes a colour-blindness simulation
  (protan, deutan, tritan) with ≥ 5:1 contrast on white, the heatmaps use `viridis`, and red is
  avoided for the q-value asterisks and the degenerate-box marker. The per-concept colours are
  the exception: with 11 to 1,000 concepts, no palette keeps them distinguishable.
- **Degenerate boxes.** In the three concept-level plots (alignment, enrichment, Spearman), a box
  whose median coincides with its first or third quartile, or whose two quartiles coincide, is
  drawn partly or wholly flat and is easy to miss; a black diamond at the median marks it
  (`mark_degenerate_boxplot_statistics()`). This is common at small *k*, where the alignment scores
  take only the values 0, 1/*k*, 2/*k*, …, so the diamond does not mean that the values have no
  spread.
- **Shared y-axes.** The model-level alignment line plot and the concept-level alignment plot of
  one dataset/similarity/*k* share the y-range `[0, 1]` (plus legend space), so they can be
  compared side by side. The two enrichment plots share one range too, computed from both
  (`enrichment_ylim()` in `libraries/compute_alignment_enrichment.py`) so that every concept,
  model-level value and its error bar fits. Their y-axis is linear from 0 to 1 and log10 above 1
  (matplotlib `symlog`, `set_enrichment_y_scale()`), with [0, 1] as tall as one decade, so a few
  very high concepts don't squash the rest. Its ticks, and so its gridlines, are 0, 0.25, 0.5,
  0.75, then 1, 2, 5, 10, … above 1; when fewer than four of them fall in the y-range (a narrow
  data-fitted range, see below), evenly spaced round ticks are used instead, so the scale stays
  readable. Because the range must fit the highest concepts, the
  model-level null-SD error bars (about 0.05) are often shorter than the markers; the shared range
  is kept on purpose, so the two plots stay comparable.
- **Data-fitted y-axes.** The similarity-comparison line plots have no concept-level counterpart,
  so their y-range is fitted to their own data (`data_fitted_ylim()`): from the lowest to the
  highest error-bar end of the three series and the reference line, plus 5% padding and the legend
  space. The alignment plot does not use the fixed `[0, 1]` range, the Spearman plot is not
  symmetric around 0, and the enrichment plot keeps the symlog axis, fitted on the axis positions
  and starting at 0 at the lowest.

## 8. Robustness tests of the whole-cortex results

Tests of the whole-cortex results, made from the main pipeline's summary tables, ISC tables,
embeddings and neighbour files; they change no pipeline result. The model-size analysis is part of
the main pipeline; every other one is an additional test with its own Snakefile, outside the main
pipeline; how to run them and their output tables are in the
[additional-tests guide](../guides/additional_tests.md). Their numbers below come from the
run of 2026-11-26 on the outputs of the main run of 2026-11-25; the checks without the Shapes tasks
were added on 2026-12-10 and 2026-12-11, on the same main outputs, and leave the earlier numbers
unchanged. Unless stated, each permutation
null uses the pipeline's relabelling stream (*N* = 10,000, seed 37), and Benjamini-Hochberg (BH)
q-values use the families given below. Every RSA test first reproduces the published coefficients
to within 10⁻⁵ and stops otherwise. Numbers below give cosine / Pearson / Spearman.

### Model size

Rule `plot_alignment_enrichment_model_size` (main pipeline, whole cortex) relates the model-level
nearest-neighbour enrichment to `parameters_millions` (total parameters) within each model family
(`model_family()`; CLIP and fine-tuned CLIP are separate), for every dataset, similarity type and
*k*. It draws the model-size line plots (section 7) and writes
`results/tsv_summaries/model_size_within_family_spearman.tsv`: one row per configuration and family
with columns `dataset`, `stimuli_type`, `similarity_type`, `number_of_neighbours`, `family`,
`number_of_models` and `spearman_rho`, Spearman's ρ of enrichment against parameter count (the
Pearson correlation of the ranks, average ranks for ties). Only families with at least three models
get a row: with two models ρ is ±1 by construction. ρ is descriptive: no p-value is computed, and
with three to five models the smallest exact two-sided p-value would be 0.33 to 0.017. The RSA
coefficients are not analysed against size. This measures size, not capability: within the Gemma 2,
Gemma 3, Gemma 4 and OpenLLaMA families only the largest models are quantised.

The layer-depth test runs the same rule on its 24 language models at 25, 50, 67 and 75% depth, on
Narratives and Nature Stories; its results are in [`model_embeddings.md`](model_embeddings.md),
section 3.

### Dependencies between the Narratives tasks

The Narratives stimuli are the dataset's tasks; the test's tables, settings and code call them
*units* (`unit`, `units`, `unit_blocks`).

The relabelling null treats the 18 Narratives tasks as exchangeable, but several of them share a
story, a speaker or a source, and dependent tasks can inflate an RSA coefficient. A permutation test
that respects these dependencies leaves no model significant, and leaving tasks out shows why: the
Narratives RSA rests on the two Shapes tasks, which stand apart from the other tasks in both the
brain and the model geometries. Without them no model survives correction. Nearest-neighbour
alignment under Spearman similarity is weaker without them but remains significant for 14 of 24
models. The leave-out checks were chosen after seeing the restricted-permutation result, so they are
exploratory.

**Blocks.** Tasks sharing a story, speaker or production source form four blocks: {`pieman`,
`piemanpni`, `bronx`, `slumlordreach`, `notthefallintact`, `black`}, Milky Way (3 tasks),
{`merlin`, `sherlock`} and Shapes (2 tasks). Five tasks have no listed relation.

Speakers and sources of the 18 tasks, from Nastase et al. (2021), *Scientific Data* 8:250,
"Stimuli" section ([PMC8479122](https://pmc.ncbi.nlm.nih.gov/articles/PMC8479122/)). "Not named"
means the paper does not name the speaker.

| Task | Story | Speaker | Source | Block |
|---|---|---|---|---|
| `pieman` | Pie Man | Jim O'Grady | live at The Moth | Moth / O'Grady |
| `piemanpni` | Pie Man (PNI) | Jim O'Grady | recorded in the scanner at PNI | Moth / O'Grady |
| `bronx` | Running from the Bronx | Jim O'Grady | recorded in the scanner at PNI | Moth / O'Grady |
| `slumlordreach` | Slumlord + Reach for the Stars | Jack Hitt; Richard Garriott | live at The Moth (one run, two stories) | Moth / O'Grady |
| `notthefallintact` | It's Not the Fall that Gets You | Andy Christie | live at The Moth | Moth / O'Grady |
| `black` | I Knew You Were Black | Carol Daniel | live at The Moth | Moth / O'Grady |
| `milkywayoriginal` | Milky Way | not named (one PNI member) | written by an affiliate of the experimenters | Milky Way |
| `milkywaysynonyms` | Milky Way, synonyms version | as above | as above | Milky Way |
| `milkywayvodka` | Milky Way, vodka version | as above | as above | Milky Way |
| `merlin` | Merlin | a participant's spoken recall | recall of a TV episode | Merlin / Sherlock |
| `sherlock` | Sherlock | a participant's spoken recall | recall of a TV episode | Merlin / Sherlock |
| `shapesphysical` | Shapes, physical description | not named | describes the animation "When Heider Met Simmel" | Shapes |
| `shapessocial` | Shapes, social description | not named | describes the same animation | Shapes |
| `21styear` | The 21st Year | Christina Lazaridi (author) | written for the study | none |
| `forgot` | The Man Who Forgot Ray Bradbury | Neil Gaiman (author) | live reading, Aladdin Theater, Portland | none |
| `lucy` | Lucy | not named | WNYC public radio (2010) | none |
| `prettymouth` | Pretty Mouth and Green My Eyes | a professional actor | J. D. Salinger, *The New Yorker* (1951) | none |
| `tunnel` | Tunnel Under the World | not named | Frederik Pohl, *X Minus One* radio (1956) | none |

The Moth / O'Grady block joins two kinds of link: `pieman`, `piemanpni` and `bronx` share a
speaker, and `pieman`, `slumlordreach`, `notthefallintact` and `black` share The Moth as their
source. The paper does not say whether one participant recalled both `merlin` and `sherlock`;
they are grouped as spoken recalls from the same lab and procedure.

**The Shapes tasks** are not stories: `shapesphysical` and `shapessocial` describe the same
moving-shapes animation ("When Heider Met Simmel") in physical or in social terms
(`stimuli/transcripts_renamed/shapes*.txt`). They have the lowest mean similarity rank to the other
tasks in the model geometry, and among the lowest in the brain geometry (only `lucy` falls between
them under cosine). Three checks on them form a test of their own, the Shapes checks
([guide](../guides/additional_tests.md), section 7): how far they sit from each other task, the
nearest-neighbour test without them (both below) and the duration and length controls without them
("Duration and length"). What makes them stand apart in the brain has not been tested.

**How far the Shapes tasks sit from each other task.** For each source (the brain and each of the
24 language models) and similarity type, every one of the 153 task pairs, the Shapes pairs
included, is ranked from the least to the most similar (tied pairs share the mean of the positions
they occupy) and the rank scaled to 0–100 (0 the least similar pair). Each Shapes task's rank with
each of the 16 other tasks is compared with a reference for that task *c*, built from the same
ranks: the mean of the ranks of *c* with the 15 other non-Shapes tasks (neither Shapes task, nor
*c* itself), computed per source; for the models, this mean is then averaged over the 24 models.
Raw similarities are never averaged, only ranks, so the reference lies on the same scale as the
Shapes ranks and does not depend on the Shapes task. The ranks are taken among all 153 pairs of the
matrix, not among the 17 other tasks of each Shapes task's row: the raw ranks 1–153 are rescaled as
100 × (rank − 1)/152, a change of scale only. A ranking within each row would always give each
Shapes task a nearest task at its top rank and a reference fixed at the middle rank for every task,
so it could not show whether a task is far from all the others; the ranks among all pairs are also
those the Spearman RSA correlates. Medians over the 16 tasks (cosine / Pearson / Spearman):

| | Brain | Models (median over models and tasks) | Reference, brain | Reference, models |
|---|---|---|---|---|
| `shapesphysical` | 8.2 / 5.6 / 4.9 | 5.3 / 5.3 / 5.3 | 64.4 / 64.8 / 64.2 | 60.7 / 60.7 / 60.4 |
| `shapessocial` | 23.0 / 14.8 / 15.5 | 17.1 / 17.1 / 17.8 | as above | as above |

`shapesphysical` is far from every other task, alike, in both geometries: its highest rank with any
task is 17.8 / 17.8 / 12.5 in the brain and, for half of the models, at most 10–11. `shapessocial` is also far
from every task in the brain (highest rank 29.6 / 20.4 / 24.3), but in the models it comes closer to
some tasks: half of the models reach a rank of 44–48 with at least one task, up to 78 / 78 / 70,
mostly with the Milky Way versions, `merlin`, `21styear` and `forgot`. So both Shapes tasks stand
apart in the brain, the physical version more; in the models the physical version stands apart
uniformly and the social one less, unevenly across tasks. Figures, in
`results/tests/shapes_checks/similarity/`: the 18 × 18 heatmaps of the pair ranks of the brain and
of every model (`similarity_heatmap_<similarity_type>.png`) and the line plots of the Shapes rows
with the references (`shapes_similarity_lineplot_<similarity_type>.png`).

**Restricted permutations** on all 18 tasks use the 240 permutations that permute the five unrelated
tasks and optionally swap {`merlin`, `sherlock`} with the Shapes block; the other two blocks stay
fixed, so 36 of the 153 pairs never change. No model reaches q < 0.05 (uncorrected p < 0.05: 1 / 2 / 1
of 24), and the smallest attainable p is 1/240 ≈ 0.004. The two ways of pairing the swapped tasks
give the same p-values for every model but one (Gemma 2 27B under cosine: 0.404 and 0.408). Swapped
permutations reach the observed ρ only for that model under cosine, whose coefficient is the lowest
(0.303; 23–24 of 120), and their null means are close to zero (median 0.10 / 0.00 / 0.05), whereas
the unswapped ones have about the observed ρ (median null mean 0.43 / 0.47 / 0.57, median 53 /
63.5 / 62 of 120 at least as large), which is what the Shapes dependence predicts.

**Leave-out checks.** To find which tasks drive the result, the published RSA was recomputed without
single tasks and blocks:

| Check | ρ, median over models | Models with q < 0.05 |
|---|---|---|
| All 18 tasks (published) | 0.428 / 0.460 / 0.549 | 24 / 24 / 24 |
| Without the 20 pairs inside a block (133 pairs) | 0.401 / 0.480 / 0.542 | not tested |
| One task per block, 72 subsets of 9 tasks | 0.413 / 0.472 / 0.499 | 3.5% / 8.2% / 8.7% of model-subset tests |
| Without any one non-Shapes task (17 tasks) | 0.421–0.501 / 0.464–0.538 / 0.545–0.615 | 23–24 / 23–24 / 23–24 |
| Without `shapesphysical` (17 tasks) | 0.242 / 0.267 / 0.381 | 0 / 0 / 22 |
| Without `shapessocial` (17 tasks) | 0.302 / 0.313 / 0.418 | 0 / 0 / 23 |
| **Without both Shapes tasks (16 tasks)** | **0.018 / 0.006 / 0.155** | **0 / 0 / 0** |
| Without `merlin` and `sherlock` (16 tasks) | 0.533 / 0.582 / 0.645 | 24 / 24 / 24 |
| Without the Shapes tasks, `merlin` and `sherlock` (14 tasks) | 0.139 / 0.147 / 0.268 | 0 / 0 / 19 |
| Without Milky Way (15 tasks) | 0.446 / 0.494 / 0.540 | 24 / 24 / 24 |
| Without the 6-task block (12 tasks) | 0.558 / 0.568 / 0.613 | 23 / 24 / 23 |

BH runs across the 24 models for each similarity type and task set. Removing any other task or block
leaves the result in place; removing both Shapes tasks removes it, so the RSA largely reflects the
Shapes tasks standing apart in both geometries. Every 72-subset test keeps one Shapes task, so its
stable coefficient does not show independence from them. Its low significance rates also reflect its
36 pairs. Keeping 16 tasks leaves 120 pairs, so the loss without Shapes is a fall in the coefficient,
not only a loss of power.

**Nearest-neighbour alignment without Shapes.** The model-level nearest-neighbour test at *k* = 5
(section 3) was repeated without both Shapes tasks. Brain and model neighbours are recomputed among
the 16 remaining tasks, the model side is relabelled with the pipeline's stream (same seed,
*N* = 10,000, ties counted), and BH runs across the 24 language models. The same code run on all 18
tasks reproduces the published model-level p-values. With 16 tasks each neighbour set holds 5 of 15
candidates instead of 5 of 17, so the null mean rises from about 0.29 to 0.33: compare each
alignment with its own null, not with the published scores. Enrichment (section 4: the alignment
divided by its own null mean) makes the two task sets comparable.

| Tasks | Median alignment | Median null mean | Median enrichment (range) | Models with p < 0.05 | Models with q < 0.05 |
|---|---|---|---|---|---|
| All 18 (published) | 0.350 / 0.378 / 0.461 | 0.294 / 0.294 / 0.293 | 1.19 / 1.29 / 1.57 (1.06–1.36 / 1.13–1.36 / 1.32–1.74) | 4 / 9 / 23 | 0 / 0 / 23 |
| Without both Shapes tasks (16) | 0.363 / 0.388 / 0.456 | 0.334 / 0.334 / 0.333 | 1.09 / 1.16 / 1.37 (0.97–1.20 / 1.01–1.23 / 1.20–1.50) | 0 / 0 / 17 | 0 / 0 / 14 |

Under Spearman similarity, local alignment depends on Shapes much less than the RSA does: the median
enrichment falls from 1.57 to 1.37, every model stays above 1.2, and 14 of 24 models still survive
correction. Under
cosine and Pearson similarity, where no model survived correction with all tasks, none reaches
even p < 0.05 without them. The regional and layer-depth analyses were not repeated without Shapes.

**Nearest-neighbour alignment with related tasks controlled.** The relabelling null treats the 18
tasks as exchangeable, but tasks of the same block (above) can sit among each other's neighbours
in both spaces: such a shared neighbour says that a task resembles a related task, not that brain
and model agree. The additional test `narratives_block_neighbours` repeats the model-level test at
*k* = 5, on all 18 tasks and on the 16 without Shapes, with the pipeline's relabelling stream (same
seed, *N* = 10,000; the model's similarity matrix is permuted in rows and columns together, which
equals the pipeline's relabelling of its neighbour lists) and BH across the 24 language models of
each test, similarity type and task set. It first reproduces the published model-level p-values
on all tasks and stops otherwise. Two analyses:

- **Decomposition.** The shared neighbours are split into pairs of tasks of the same block and the
  others, and each part is tested against its own relabelling null (the same permutations).
- **Own block excluded.** Each task's own block is removed from its candidates in both spaces, the
  *k* = 5 neighbours are taken among the rest (11 to 17 candidates, depending on the block), and
  the test is repeated with the same exclusion in every relabelling.

In the brain, 22 of the 90 neighbour slots (*k* = 5 × 18 tasks, Spearman similarity) are tasks of
the same block: 14 in the six-task Moth / O'Grady block, 4 in Milky Way and 2 each in
`merlin`/`sherlock` and Shapes. The models place even more there (a median of 25.5 slots in the
Moth / O'Grady block alone). Medians over the 24 models (cosine / Pearson / Spearman):

| Tasks | Shared neighbours: observed (null mean) | Same block: observed (null mean), enrichment | Other pairs: observed (null mean), enrichment | Own block excluded: enrichment (range) | Own block excluded: models with p < 0.05 / q < 0.05 |
|---|---|---|---|---|---|
| All 18 | 31.5 (26.4) / 34 (26.4) / 41.5 (26.4) | 15 (5.0), 3.00 / 17 (5.6), 3.04 / 20 (6.5), 3.10 | 16 (21.4), 0.75 / 17 (20.8), 0.82 / 21 (19.9), 1.05 | 1.10 (0.90–1.32) / 1.19 (1.03–1.32) / 1.26 (1.06–1.48) | 1 / 0, 5 / 0, 11 / 0 |
| Without Shapes (16) | 29 (26.7) / 31 (26.7) / 36.5 (26.7) | 14 (5.0), 2.80 / 16 (5.7), 2.82 / 18 (6.6), 2.72 | 16 (21.7), 0.74 / 15 (21.1), 0.71 / 18 (20.0), 0.90 | 0.98 (0.77–1.10) / 1.04 (0.92–1.16) / 1.07 (0.86–1.22) | 0 / 0, 0 / 0, 0 / 0 |

The excess of shared neighbours over chance comes from the same-block pairs: they are about three
times as frequent as chance for every model (all 24 significant under each similarity type), while
the other pairs are at or below chance (no model significant). With each task's own block excluded,
no model survives correction under any similarity type, on 18 or on 16 tasks; on 18 tasks under
Spearman similarity 11 of 24 models keep uncorrected p < 0.05. The local alignment of Narratives,
including the 14 models that survive without Shapes, therefore reflects related tasks being near
each other in both spaces. Most of it comes from the Moth / O'Grady block, whose tasks share a
speaker or a production source rather than a text. The regional and layer-depth analyses of
Narratives use the same statistic and were not repeated with the blocks controlled.

Taken together: without Shapes the RSA result disappears, with or without the duration control,
and the local result partly survives under Spearman similarity, but it does not survive once the
related tasks are controlled (previous paragraph). Because the models also place Shapes
apart, content contributes; whether the distance on the brain side comes from content alone was not
tested.

### Duration and length

For Narratives (scan length 7.35–56.2 min, 18 tasks) and Nature Stories (9.70–14.33 min, 11 stories).
Duration is the shortest scan length entering a story's ISC × TR; the covariate is −|Δlog duration|,
or −|Δlog `n_tokens`| for each model's own token counts. Partial RSA removes the covariate from the
rank-transformed brain and model similarities and relabels the model residuals; BH runs across the
24 models of each similarity type.

| Dataset | Published ρ | ρ controlling for duration | ρ controlling for tokens | Models with q < 0.05: published, duration, tokens |
|---|---|---|---|---|
| Narratives | 0.428 / 0.460 / 0.549 | 0.424 / 0.468 / 0.549 | 0.431 / 0.468 / 0.554 | 24 / 24 / 24 in all three |
| Nature Stories | 0.237 / 0.210 / 0.197 | 0.221 / 0.234 / 0.241 | 0.230 / 0.196 / 0.196 | 0 / 1 / 1; 0 / 3 / 2; 0 / 1 / 1 |

Duration similarity does not predict brain geometry (one-sided upper-tail p ≥ 0.79 in Narratives,
≥ 0.17 in Nature Stories) or any model's geometry (no q < 0.05). Mean ISC per story is not associated
with duration (ρ = 0.18, p = 0.48 and ρ = −0.12, p = 0.73) or with mean tokens (ρ = −0.003, p = 0.99
and ρ = 0.15, p = 0.66); in Narratives its association with the number of subjects is ρ = 0.43,
p = 0.075. Duration and length therefore do not explain the Narratives RSA or its contrast with
Nature Stories. This is a pairwise control: it does not exclude every effect of duration on the ISC.

**Without the Shapes tasks.** The same tests on the 16 other Narratives tasks (geometries, ranks and
permutations recomputed on them; BH across the 24 models of each similarity type), computed by the
Shapes checks. The plain RSA is
already null there (median ρ 0.018 / 0.006 / 0.155, no model with q < 0.05; tested in the
dependency section above), so no effect is left for duration or length to explain:

| Narratives, 16 tasks | Plain ρ | ρ controlling for duration | ρ controlling for tokens | Models with q < 0.05: duration, tokens |
|---|---|---|---|---|
| Median over the 24 models | 0.018 / 0.006 / 0.155 | 0.029 / 0.038 / 0.167 | 0.033 / 0.038 / 0.168 | 0 / 0 / 0 in both |

Under Spearman similarity 7 of 24 models have uncorrected p < 0.05 in each partial RSA, none after
correction. Duration similarity does not predict the brain geometry (ρ −0.097 / −0.165 / −0.123,
p ≥ 0.73) or any model's geometry (no q < 0.05), and mean ISC is not associated with duration
(ρ = 0.28, p = 0.30), mean tokens (ρ = 0.24, p = 0.37) or the number of subjects (ρ = 0.33,
p = 0.22).

### Why the similarity types differ on Narratives

On Narratives at *k* = 5, local alignment is significant for almost every model under Spearman
similarity but for few under cosine or Pearson. Two explanations are tested, both from the existing
parcel time series and model neighbours: the number of subjects per story (14–75;
the leave-one-out ISC grows with it, and only Spearman similarity is insensitive to a monotonic
change of scale), and the skew of the ISC vectors across parcels (median skewness 1.74; the 17
parcels with the highest mean ISC carry a median 57% of each story's variance around its mean). For
each condition the brain neighbours and the model-level alignment of the 24 language models were
recomputed, and tested with the pipeline's relabelling null (same seed and permutations,
*N* = 10,000, ties counted exactly; see section 3), BH across the 24 models:

| Condition | Models with p < 0.05 (cosine / Pearson / Spearman) | Models with q < 0.05 |
|---|---|---|
| Published ISC | 4 / 9 / 23 | 0 / 0 / 23 |
| Every story subsampled to 14 subjects (20 seeded draws; median, range) | 22 (9–24) / 14.5 (2–23) / 23 (20–24) | 22 (0–24) / 1 (0–23) / 23 (19–24) |
| Without the 17 highest-ISC parcels | 22 / 24 / 23 | 22 / 24 / 23 |
| log(ISC + 0.05) | 16 / 23 / 23 | 10 / 23 / 23 |

The subsampled ISC was recomputed with `compute_leave_one_out_isc()`, after the same truncation to
the shortest run and averaging of repeated runs as the pipeline (the full recomputation reproduces
the published ISC exactly). The offset 0.05 makes every value positive (23 of the 3600 ISC values
are ≤ 0, the smallest −0.041); it reduces the median skewness to 0.30. The 17 parcels (label IDs 15,
16, 44, 74, 76, 77, 78, 79, 81, 116, 117, 148, 149, 183, 187, 188, 189) include 9 of the language
region: 7 of its 9 auditory parcels and 2 of its 8 language parcels.

- **Skew is the main cause for both cosine and Pearson similarity.** Removing the 17 parcels brings
  Pearson to 24 and cosine to 22 of 24 corrected models, as many as Spearman; log-transforming
  brings Pearson to 23 but cosine only to 10. These parcels, mostly auditory, have high ISC in every
  story, so they dominate every story's vector and make the stories look alike.
- **The number of subjects also matters for cosine similarity.** With equal numbers, cosine reaches
  a median of 22 corrected models, but the result varies widely between draws (0–24). Why cosine is
  more sensitive to it than Pearson was not tested; cosine does not centre the vectors, so a
  pattern shared by all stories weighs on it more.
- **Spearman similarity is stable under every condition** (23 of 24 models).

So the gap between the similarity types comes from a few high-ISC, mostly auditory parcels and, for
cosine, also from the unequal numbers of subjects. No pipeline result changed.

### Models with random weights

The model-level test says that the brain's and a model's neighbourhoods agree more than chance, not
why. A model with random weights keeps what architecture and preprocessing give without training:
a language model keeps its trained tokenizer, so captions sharing words or length can stay close
after mean pooling; a vision transformer with random weights is still a projection of the pixels.
The additional test `untrained_models` embeds the Caption Scene stimuli again with four models
(BLOOMZ-3B and Gemma 2 2B on the captions, DINOv2 ViT-S/14 and ViT-S/16 ImageNet-21K on the
images) built from their configuration with the library's standard random initialisation (seed 0),
with the same tokenizer or image processor, layer, pooling, capping, similarity types, *k*,
relabellings and seed as the main pipeline, and runs the whole-cortex model-level test on them.
The test first reproduces the published p-values of the trained models. q-values of the random
models are BH across the four random models of a similarity type and *k*.

Spearman similarity, enrichment (p; q), trained and random weights:

| Model | *k* = 5 trained | *k* = 5 random | *k* = 25 trained | *k* = 25 random | *k* = 125 trained | *k* = 125 random |
|---|---|---|---|---|---|---|
| BLOOMZ-3B | 1.357 (0.068) | 1.355 (0.069; 0.19) | 1.188 (0.0002) | 1.097 (0.024; 0.078) | 1.080 (0.0001) | 1.037 (0.004; 0.007) |
| Gemma 2 2B | 1.282 (0.11) | 1.315 (0.094; 0.19) | 1.183 (0.0001) | 1.088 (0.039; 0.078) | 1.088 (0.0001) | 1.042 (0.003; 0.007) |
| DINOv2 ViT-S/14 | 1.043 (0.44) | 1.035 (0.45; 0.60) | 1.239 (0.0001) | 1.030 (0.26; 0.34) | 1.067 (0.0001) | 1.025 (0.007; 0.007) |
| ViT-S/16 ImageNet-21K | 1.282 (0.11) | 0.959 (0.60; 0.60) | 1.213 (0.0001) | 1.006 (0.45; 0.45) | 1.047 (0.0001) | 1.027 (0.006; 0.007) |

- At *k* = 25 the random vision models are at chance under every similarity type (enrichment
  1.006–1.043, no p < 0.05): their alignment needs training.
- The random language models keep about half of the trained models' excess over chance at
  *k* = 25 (Spearman 52% and 48%; cosine 54% and 58%, q = 0.035; Pearson 33% and 44%, not
  significant after correction) and are not significant after correction under Spearman
  similarity.
- At *k* = 125 every random model is above chance under Pearson and Spearman similarity
  (q ≤ 0.02), with 36–57% of the trained excess; under cosine similarity only Gemma 2 2B reaches
  p < 0.05 (q = 0.052).
- At *k* = 5 no test is informative: the trained models themselves are mostly not significant.

The trained models therefore align better than their random versions at every *k* ≥ 25, but part
of the alignment, about half for the language models, does not need training. This run has one
seed per model and the whole cortex only; more seeds, the visual and language regions, and
controls on caption length and simple image properties would show how stable the random level is
and which stimulus properties produce it.

## Changes

Changes to the methods described above, oldest first. Each entry gives when the change happened,
what changed and why. The sections above always describe the current code.

### 2026-10-02 09:50 — one random stream for every null

Until then, shuffle *i* of the relabelling null used `default_rng(random_seed + i)`, while the
Spearman null drew from one `default_rng(random_seed)` stream. Now every null draws from one
stream (section 2), so the alignment and Spearman tests of a dataset use the same permutations.
Results computed before the full rerun of 2026-10-02 use the old scheme.

### 2026-10-05 11:10 — file renamed

Renamed from `2026-10-02_0925_statistics.md` to `statistics.md` (living reference pages carry no
date in their name); the dated note of section 2 moved to the entry above. The content was
checked against the current code (function names, columns, `config.yaml` values) and needed no
other change.

### 2026-10-06 16:30 — plot layout conventions moved here; TODO ID and attribution block removed

The plot layout conventions (titles, legends, model order, colours, degenerate boxes, shared
y-axes) moved here from the "Outputs" section of `README.md`, which now links to this page,
together with the note on Spearman alignment under the `spearman` similarity (section 6). The
TODO reference in the entry of 2026-10-02 was removed, and the AI attribution block at the end was
replaced by the note under the title.

### 2026-10-07 16:30 — null SD drawn as the error bar of the model-level points

At the developer's request, the model-level enrichment and Spearman plots now draw each model's
null SD as the error bar of its point, instead of as a grey interval "Null ± 1 SD" around the
reference line (enrichment = 1, ρ = 0), which they had done since 2026-10-02. The y-labels read
"± null SD", the y-ranges fit value + null SD, and section 7 explains that the bar is the spread
of the null, not a confidence interval.
The developer chose to keep the shared y-range of the two enrichment
plots, even though the bars are often shorter than the markers there.

### 2026-10-09 15:14 — similarity-comparison line plots

At the developer's request, new line plots show the cosine, Pearson and Spearman versions of the
model-level alignment, enrichment and Spearman line plots in one figure, so the effect of the
similarity type is visible at a glance. Section 7 describes them; the existing plots did not
change.

### 2026-10-12 09:51 — degenerate-box marker described as the code draws it

Section 7 said the diamond marks boxes with no spread, in the alignment and Spearman plots. The
code also marks a box whose median equals one of its quartiles, which is frequent at small *k*,
and does so in the enrichment plot too; the text now says this. The heading of this section lost
its number, like the other living documents. No plot changed.

### 2026-10-13 17:50 — Spearman null drawn from the computed null

The dashed reference line of the Spearman plots was a constant ρ = 0 and nothing said why.
Section 6 now shows that 0 is the exact expectation of the relabelling null and reports the
measured null means. The model-level Spearman line plot now draws each model's computed null mean
± null SD in grey, instead of the null SD around the observed ρ; the dashed line at 0 stays. The
other plots did not change.

### 2026-10-13 18:21 — Spearman error bars back on the observed ρ

At the developer's request, the model-level Spearman line plot again draws the null SD around the
observed ρ, as before 17:50. The grey dash at each model's computed null mean stays, now without
a bar.

### 2026-10-14 15:30 — families of the region analyses

Section 5 now says that the brain-model and Spearman results of the language and visual regions,
added on this day, form their own families, with the models of one modality only.

### 2026-10-14 17:45 — summary tables moved to `results/tsv_summaries/`

The summary tables (`all_*.tsv`) are now written to `results/tsv_summaries/` instead of
`results/`; the paths on this page were updated.

### 2026-10-14 18:50 — more ticks on narrow enrichment axes

The enrichment y-axis used only the fixed ticks 0, 0.25, 0.5, 0.75, 1, 2, 5, …. On the
similarity-comparison enrichment plots, whose range is fitted to the data and can be as narrow as
0.97–1.05, this left only the tick at 1, hidden under the reference line, so the scale could not
be read. When fewer than four fixed ticks fall in the range, evenly spaced round ticks are now
used.

### 2026-11-05 18:20 — robustness checks recorded

New section 8 records one-off checks of model size, dependencies between the Narratives units,
and story duration and length. They change no pipeline result. The main finding is that the
Narratives RSA depends on the two Shapes units.

### 2026-11-09 10:00 — speakers of the Narratives units

The section on dependencies between the Narratives units named its four blocks but did not say
which speaker or source links the units in each block. A table now lists the speaker and source
of each of the 18 units, taken from the Narratives data paper, and the block it belongs to.

### 2026-11-09 14:30 — ties in the model-level test, Benjamini-Yekutieli check, Narratives similarity types

Section 3 now describes a defect found during the Narratives check below: the model-level
nearest-neighbour p-value misses ties with the observed mean, so it is too small where the null is
coarse. Section 5 records how many corrected effects survive Benjamini-Yekutieli, which holds under
any dependence between the tests. Section 8 gains a subsection testing why Narratives local
alignment depends on the similarity type: mostly the skew of the ISC vectors, and for cosine also
the unequal numbers of subjects.

### 2026-11-09 16:06 — Narratives dependency check reordered

The subsection on dependencies between the Narratives units listed the leave-out results before the
restricted-permutation result that motivated them, and did not say why dependent units matter. It
now opens with the reason for the check, its finding and its exploratory status, describes the
Shapes units in their own paragraph, and gives the restricted permutations before the leave-out
checks. No number changed.

### 2026-11-10 19:07 — model-level test counts ties; dependence check recomputed

The model-level nearest-neighbour test compared float means of the observed and relabelled scores,
summed in different orders, so null means exactly equal to the observed mean could fall just below
it and were not counted: where the null is coarse (Narratives, Nature Stories), p-values were too
small. The test now compares integer sums of common neighbours (section 3), and the pipeline results
were rebuilt. Section 5's Benjamini-Yekutieli check was recomputed from the new p-values: whole
cortex 292 → 286 (BH) and 244 → 241 (BY), language region 38 → 37 (BH), visual region 126 → 125
(BH); Nature Stories under Spearman similarity 6 → 3 (BH) and 3 → 1 (BY); language-region Narratives
under cosine similarity 20 → 18 (BH).

### 2026-11-13 12:20 — Benjamini-Yekutieli check removed

Section 5 no longer has the "check under arbitrary dependence", a one-off count of the tests that
survive Benjamini-Yekutieli as well as Benjamini-Hochberg. The developer decided that BH is the
correction of the project and that BY is too conservative for this experiment; the check would be
redone only if a reviewer asks about the dependence between the tests.

### 2026-11-16 15:42 — block-wise similarity and output layout moved here from the README

Section 1 now says that no full similarity matrix is built, and section 3 where the p-values and
relabelled scores are written and the column layout of the model-model summary table. These facts
were in the README, which now links here. Nothing in the analysis changed.

### 2026-11-25 12:00 — similarity types and neighbour ties defined

Section 1 now defines the three similarity types as the code computes them, says that only model
vectors are capped, and how ties at the *k*-th neighbour are broken, so that the methods section
can be written from this page alone. Nothing in the analysis changed.

### 2026-11-25 15:00 — Spearman RSA named as such

Section 6 is now headed "Spearman RSA (global alignment)" and says how it differs from the
Spearman similarity type, which the old heading "Spearman alignment" did not; the size analysis
states that it uses total parameter counts. Wording only.

### 2026-11-26 12:00 — robustness checks rerun as additional tests

Section 8: the Narratives dependency checks, the duration and length controls and the
similarity-type check are now additional tests with their own Snakefiles
([`additional_tests.md`](../guides/additional_tests.md)), instead of one-off scripts that no longer
existed; only the model-size analysis is still a one-off check. Their numbers were replaced by the
tests' first run (2026-11-26), on the outputs of the main run of 2026-11-25. They differ from the
2026-11-05 and 2026-11-09 values because the model similarities now use the capped embeddings
(section 1): the published Narratives RSA is 0.428 / 0.460 / 0.549 instead of 0.395 / 0.469 /
0.550, and Nature Stories 0.237 / 0.210 / 0.197 instead of 0.099 / 0.168 / 0.196. The conclusions
hold, with three corrections: the two pairings of the swapped blocks differ for one model; swapped
permutations reach the observed coefficient for that one model under cosine; and removing the
highest-ISC parcels now lifts cosine too (22 of 24 corrected models, previously 11), so skew
explains both cosine and Pearson rather than mainly Pearson.

### 2026-11-26 17:30 — concept boxplots renamed; model-size analysis in the pipeline

The concept-level "scatterplots" are now called boxplots in the rule, script and folder names, so
the note on the historical name is gone from section 7. Section 7 describes the new model-size line
plots. Section 8, "Model size": the one-off check of 2026-11-05 (a permutation test of parameter
count against RSA coefficient and enrichment across all models of a modality, with BH q-values,
smallest q 0.396 language / 0.456 vision, computed on the tables from before the switch to capped
model vectors) is replaced by the pipeline rule's within-family Spearman's ρ of the enrichment,
without p-values; the RSA outcome is dropped, at the developer's request.

### 2026-11-27 13:40 — robustness tests

Section 8 is called "Robustness tests of the whole-cortex results" and calls each of its analyses a test instead of a check, like the other additional tests.

### 2026-11-30 10:40 — model size at every layer depth

Section 8, "Model size": the layer-depth test runs the model-size analysis at every depth.

### 2026-12-10 15:15 — nearest-neighbour alignment without Shapes

Section 8, "Dependencies between the Narratives units", said that the nearest-neighbour results had
not been repeated without the Shapes units. The Narratives dependency test now repeats the
model-level nearest-neighbour test at *k* = 5 without them; its result and the shift of the null
with fewer units are given after the leave-out table, and the opening paragraph summarises it.

### 2026-12-10 16:05 — summary tables over the models

Section 5: the new `summary_*.tsv` tables count the tests with p < 0.05 and q < 0.05 with the same
Benjamini-Hochberg families as the plots; the statement that the summary tables hold uncorrected
p-values only now applies to the `all_*.tsv` tables.

### 2026-12-11 10:30 — Shapes checks: enrichment and duration control without Shapes

Section 8: the table of nearest-neighbour alignment without the Shapes units gains the median
enrichment and its range, and the comparison in the text uses enrichment instead of the difference
between alignment and null mean. The duration and length controls gain a paragraph and a table for
the 16 Narratives units without Shapes. Both answer a supervisor's request to repeat these checks
without the Shapes units; the published numbers did not change.

### 2026-12-11 11:30 — how far the Shapes units sit from each other unit

Section 8, "Dependencies between the Narratives units": new paragraph and table on the rank of each
Shapes unit's similarity to every other unit in the brain and in the language models, against a
reference for a typical unit, from the new output of the Narratives dependency test. Added at a
supervisor's request.

### 2026-12-11 12:00 — why the Shapes ranks are taken among all pairs

Section 8: the paragraph on how far the Shapes units sit from each other unit now says that each
rank is the rank of the pair among all 153 pairs, rescaled from 1–153 to 0–100, and why a ranking
within each unit's row would not answer the question. Added after the developer asked why the
scale is 0–100.

### 2026-12-11 12:20 — how the Shapes reference is computed

Section 8: the Shapes paragraph now gives the order of the steps (rank all 153 pairs, Shapes pairs
included, then average the ranks of each unit with the other non-Shapes units, then average over
the models), that raw similarities are never averaged, and how ties are ranked. Added after the
developer asked how the reference line is computed.

### 2026-12-11 14:00 — Shapes figure paths

Section 8: the Shapes figures are now in subdirectories of
`results/tests/narratives_dependencies/pictures/`.

### 2026-12-11 15:00 — Narratives tasks

Section 8: the Narratives stimuli are called tasks, the dataset's own name for them, instead of
units, including in the heading "Dependencies between the Narratives tasks"; a sentence says that
the tables, settings and code still call them units. The Nature Stories count in "Duration and
length" says stories.

### 2026-12-14 10:40 — one-off Shapes checks recorded

Section 8, "Dependencies between the Narratives tasks": the four checks of 2026-12-10 that the
workflow does not compute (time window, participants, acquisition, per-parcel ISC profile) are
recorded at the end of the section, with their numbers and a warning that they are not reproducible
from the repository. They were kept only in a working draft outside the project, now deleted. The
sentence saying that what sets the Shapes tasks apart in the brain had not been tested now points to
them.

### 2026-12-14 15:30 — Shapes checks as their own test; one-off checks removed

Section 8: the three checks on the Shapes tasks that the workflow computes (similarity ranks,
nearest-neighbour test and duration and length controls without Shapes) are now one test, the
Shapes checks, and the figure paths point to its output folder; the similarity figures now include
the 18 × 18 heatmaps of every source. The block on the four one-off checks (time window,
participants, acquisition, per-parcel ISC profile) was removed at the developer's request, since no
script of the repository computes them, and the closing summary keeps only what the workflow
computes.

### 2026-12-14 16:30 — nearest-neighbour alignment with related tasks controlled

Section 8, "Dependencies between the Narratives tasks": new paragraph and table on the additional
test `narratives_block_neighbours`, which splits the shared neighbours into same-block pairs and
the others and repeats the nearest-neighbour test with each task's own block excluded. The local
alignment of Narratives does not survive the control; the closing summary says so.

### 2026-12-14 17:30 — models with random weights

Section 8: new subsection on the additional test `untrained_models`, which runs the Caption Scene
model-level test on four models with random weights beside their trained versions.
