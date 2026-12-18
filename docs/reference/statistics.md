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
modality. `regional_alignment_summary.tsv` compares each region with the whole cortex using the
same per-class families on both sides, so its whole-cortex counts can exceed those of the
whole-cortex summary, where the language and vision models of a configuration are corrected
together (for Caption Scene, 253 against 241 significant nearest-neighbour configurations).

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
- **p-value:** upper tail, (*b* + 1)/(*N* + 1) as in section 3, a relabelled ρ equal to the
  observed one counting towards *b* (see "Ties in the RSA test" below);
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

**Ties in the RSA test.** With few values ρ takes few distinct values, so a relabelling can
give exactly the observed ρ: at model level on Nature Stories (55 pairs of stories; in the
main run 86 such relabellings in 65 of the 144 tests of the three similarity types and the two
brain regions, at most 5 in one test), and at concept level on both story datasets, where a
concept has 10 or 17 values and most tests have such relabellings. No model-level tie occurs on
Narratives with all 18 tasks (153 pairs). Two equal coefficients are sums taken in a different
order and differ by about 10⁻¹⁶ in either direction, so the script counts a relabelled
coefficient as at least as large when it is not more than `RSA_TIE_TOLERANCE` = 10⁻¹² below the
observed one (`workflow/libraries/relabelled_rsa.py`; the additional tests
`narratives_dependencies`, `model_dependence` and `duration_length_controls` use the same
constant, and so does `similarity_type_check` when it compares mean alignment scores). Two
different
coefficients of *m* values differ by at least 0.25/(*m*(*m*² − 1)/12): 1.8 × 10⁻⁵ for 55 pairs,
3 × 10⁻⁹ for the 999 values of a concept of the 1000-stimulus datasets, so the tolerance never
joins two different values there. With the 499,500 pairs of a 1000-stimulus dataset the
model-level coefficient is continuous in practice and the tolerance changes nothing.
Counting ties only raises p-values (by at most 0.0004 at model level, all on Nature Stories),
and it changes no count of significant results: in every Benjamini-Hochberg family of the main
run and of the four layer-depth runs, and in the tables of the additional tests that read the
RSA results, the numbers of tests with p < 0.05 and with q < 0.05 are the same as with the
exact comparison.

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

- **Printed size.** Every figure is drawn at the size it is printed, so its text prints at the
  size set in the code: the widths are the journal's artwork widths (Elsevier: 90 mm single
  column, 140 mm one and a half columns, 190 mm full width) and the manuscript's text width
  (160 mm, A4 with 2.5-cm margins). Every text is 5 pt, except the text drawn at the data (the
  significance asterisks and the change labels of the Shapes enrichment plot), which is 4 pt;
  line widths and marker sizes are set for that size. The style is set once, as matplotlib
  `rcParams`, when a plotting script imports `visualisation_utils.py`.
- **Same spacing on every model or task axis.** In every plot whose x-axis lists models or tasks
  (the plots with one point or box per model, and the two Shapes line plots), neighbouring labels
  are 3.6 mm apart (`X_TICK_SPACING`) and the axes are 31 mm high (`AXES_HEIGHT`). 3.6 mm is the
  spacing that fits the 38 Caption Scene models in the text width. The axes are therefore as wide
  as their labels need (`size_axes()`), the figure is cropped to its content when saved, and its
  size follows from it: about 158 mm wide for Caption Scene, 145 to 160 mm for the story
  datasets with the legend on the right, 115 to 135 mm for NSD. The RSA plots label the null line
  "Null expectation (ρ = 0)", short enough for their legend to stay on the right. The model-size line plots are
  190 × 110 mm and the ISC-profile figures of the Shapes test 190 mm wide. Three kinds of figure
  are meant for the screen, not for print, and keep a size that grows with their content: the alignment and p-value heatmaps (one cell per pair of up
  to 39 models and the brain) and the Shapes similarity heatmaps (25 panels). Each figure is
  saved twice, as a 300-dpi PNG and, with the same name, as a vector PDF (fonts embedded as text),
  the format the journal asks for.
- **Titles and labels.** Titles read `<level> <quantity>` (for example "Model-level brain-model
  alignment enrichment"), with `dataset: …, similarity: …, neighbours: …` on the second line.
  Y-axis labels read `<quantity>`, with `± <error>` on a second line when the plot has error
  bars, so that they fit the height of the printed figure.
- **Legend.** Outside the axes, so it never hides data: on the right, in one column, when the
  figure then still fits the text width, otherwise below the axes, in as many columns as fit
  their width (`place_legend()`, called by `save_figure()` once the axes are final). In practice
  it is on the right for the story datasets and NSD, and below for Caption Scene (38 models) and
  the two Shapes line plots. The heatmaps are the exception: their only legend (the stimulus-type colours) sits in the figure's
  bottom-left corner. Concept names are never listed.
- **Model order.** The same in every plot: model family (alphabetical), then number of parameters
  (`parameters_millions` in `config/config.yaml`), then model name, then stimulus type
  (`model_sort_key()` in `libraries/manage_model_metadata.py`). The order of the `models:` block
  does not matter. In the heatmaps the brain comes after all models. Every non-heatmap plot draws
  dashed vertical lines between model families, with the family names above the axes on two
  alternating rows, so the names of neighbouring small families do not overlap. Model names are
  vertical, so that 38 of them fit side by side in the text width.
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
  one dataset/similarity/*k* share the y-range `[0, 1]`, so they can be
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
  highest error-bar end of the three series and the reference line, plus 5% padding. The alignment plot does not use the fixed `[0, 1]` range, the Spearman plot is not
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
them under cosine). The Shapes checks ([guide](../guides/additional_tests.md), section 7) test
how far they sit from each other task and the nearest-neighbour test without them (both below),
the duration and length controls without them ("Duration and length"), and what else sets them
apart from the other tasks besides their content ("What else sets the Shapes tasks apart",
below).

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

**What else sets the Shapes tasks apart.** Besides their content, the two Shapes tasks differ from
the 16 others in how the scans were made and in what the subjects saw. The Shapes checks describe
these differences from the release's metadata (`code/event_meta.json`, `participants.tsv` and the
BOLD sidecars of the raw scans) and from the ISC. They reproduce the one-off scripts of a
collaborator, and add the ISC on the story window, the prior viewing and the check of the
sidecars:

- **Time window.** The ISC uses every scan whole, cut at its end to the shortest scan of the task:
  309 volumes (463.5 s) for both Shapes tasks. In the Shapes scans the story starts at volume 33
  (49.5 s, from `event_meta.json`) and lasts 270 (`shapesphysical`) and 272 volumes
  (`shapessocial`); before it, the Shapes audio has a 37 s introduction and silences of 7 s and
  5 s (Nastase et al., 2021). The other tasks start their story within the first 22 volumes.
  Recomputed on the story window alone (each scan cut to the story onset and duration of
  `event_meta.json`), the mean ISC over the 200 parcels falls from 0.168 to 0.137
  (`shapesphysical`) and from 0.201 to 0.175 (`shapessocial`); in the other tasks it changes by at
  most 0.020. The release's own ISC code cuts the scans the same way, then also drops the first 6
  volumes of the story, which this check keeps, so the story-window ISC is close to the published
  ISC but not identical. `event_meta.json` gives one onset per task: in 2 of the 36
  `milkywayoriginal` and `milkywayvodka` scans the story starts 5 and 4 volumes earlier than in the
  others (13.5 s and 15 s instead of 21 s in their `events.tsv`), so for these two subjects the
  window starts that much after the story onset, as in the release.
- **Participants and prior viewing.** 59 and 58 subjects, 58 of them in both tasks; 49 of the 59
  were scanned on no other task. 32 of 59 (`shapesphysical`) and 29 of 58 (`shapessocial`) watched
  the animation before hearing the story (`participants.tsv`), the others after it.
- **Acquisition.** The Shapes tasks are the only ones scanned with the Prisma protocol at 2.0 mm
  isotropic, multiband 4 (May 2015 – July 2016); the other tasks were scanned on the Skyra
  (3 × 3 × 4 mm) or on the Prisma at 2.5 mm, multiband 3 (Nastase et al., 2021, Table 1). The
  sidecars confirm the scanner of every task, and that only the Shapes scans use the sequence
  `epfSM2d1_96` with an echo time of 39 ms; they also show the 1.52 s TR of `milkywaysynonyms`
  ("Duration and length").
- **ISC profile.** Parcel by parcel, each Shapes task's ISC is compared with the mean and SD of
  the 16 other tasks (*z*). On the whole scan the visual network (29 parcels) has a mean *z* of
  3.92 (`shapesphysical`) and 4.58 (`shapessocial`), with 22 and 23 parcels above 2 SD; on the
  story window, 2.09 and 2.95, with 14 and 17 parcels. The correlation across parcels of each
  Shapes profile with the mean profile of the 16 others rises from 0.600 to 0.661 and from 0.672
  to 0.732; each of the 16 correlates 0.87–0.97 with the mean of the other 15 (0.86–0.97 on the
  story window).

So part of the Shapes tasks' distinct brain profile, mostly visual, comes from the part of the
scan before the story, and what is left cannot be separated from their scanner protocol or from
the animation seen by half of the subjects before the story. The RSA and the nearest-neighbour
test were not rerun on the story-window ISC.

Taken together: without Shapes the RSA result disappears, with or without the duration control,
and the local result partly survives under Spearman similarity, but it does not survive once the
related tasks are controlled (above). Because the models also place Shapes apart, content
contributes; but the Shapes tasks also differ from every other task in their scanner protocol, in
what precedes the story in the scan, and in the animation that half of the subjects saw first, so
the distance on the brain side cannot be attributed to content alone.

### Duration and length

For Narratives (scan length 7.35–56.2 min, 18 tasks) and Nature Stories (9.70–14.33 min, 11 stories).
Duration is the shortest scan length entering a story's ISC × TR: 1.5 s for Narratives, except
1.52 s for the 17 `milkywaysynonyms` scans (the `RepetitionTime` of their BOLD sidecars), and
2.0 s for Nature Stories; the covariate is −|Δlog duration|,
or −|Δlog `n_tokens`| for each model's own token counts. Partial RSA removes the covariate from the
rank-transformed brain and model similarities and relabels the model residuals; BH runs across the
24 models of each similarity type.

| Dataset | Published ρ | ρ controlling for duration | ρ controlling for tokens | Models with q < 0.05: published, duration, tokens |
|---|---|---|---|---|
| Narratives | 0.428 / 0.460 / 0.549 | 0.423 / 0.467 / 0.549 | 0.431 / 0.468 / 0.554 | 24 / 24 / 24 in all three |
| Nature Stories | 0.237 / 0.210 / 0.197 | 0.221 / 0.234 / 0.241 | 0.230 / 0.196 / 0.196 | 0 / 1 / 1; 0 / 3 / 2; 0 / 1 / 1 |

Duration similarity does not predict brain geometry (one-sided upper-tail p ≥ 0.80 in Narratives,
≥ 0.17 in Nature Stories) or any model's geometry (no q < 0.05). Mean ISC per story is not associated
with duration (ρ = 0.17, p = 0.50 and ρ = −0.12, p = 0.73) or with mean tokens (ρ = −0.003, p = 0.99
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
| Median over the 24 models | 0.018 / 0.006 / 0.155 | 0.028 / 0.037 / 0.166 | 0.033 / 0.038 / 0.168 | 0 / 0 / 0 in both |

Under Spearman similarity 7 of 24 models have uncorrected p < 0.05 in each partial RSA, none after
correction. Duration similarity does not predict the brain geometry (ρ −0.100 / −0.168 / −0.128,
p ≥ 0.74) or any model's geometry (no q < 0.05; 2 models with uncorrected p < 0.05 under
Spearman similarity), and mean ISC is not associated with duration (ρ = 0.27, p = 0.32), mean
tokens (ρ = 0.24, p = 0.37) or the number of subjects (ρ = 0.33,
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
images) built from their configuration with the library's standard random initialisation, once
per seed (0–4), with the same tokenizer or image processor, layer, pooling, capping, similarity
types, *k*, relabellings and seed as the main pipeline. `from_config` randomises every weight,
the token embeddings included: what a random language model still receives is which tokens a
caption contains. The test runs the model-level test on the trained and random embeddings in the
whole cortex, in the visual region and in the language region (language and auditory parcels,
see [`brain_regions.md`](brain_regions.md)), and first reproduces the published p-values of the
trained models in the whole cortex and in the region of their own stimulus type.

Beside the models it tests five simple stimulus properties in the same way, as controls: the
length in characters of the English captions (as the language models read them) and of the
Chinese captions (as the participants read them); a 16 × 16 RGB version of each image (768
values, area-averaged); the mean of its greyscale image (luminance); and its joint RGB histogram,
8 bins per channel (512 fractions). The pixel and histogram vectors get their neighbours under
each similarity type, without the cap, which is defined for model embeddings only. A single number
has no cosine, Pearson or Spearman similarity, so the lengths and the luminance get their
neighbours by absolute difference, with ties broken at random under the configured seed: ties are
common (the Chinese captions have only 12 distinct lengths), and a neighbour list of 25 then falls
entirely within tied concepts. These neighbours are the same under every similarity type; only the
brain side changes.

q-values: a trained model in the whole cortex keeps its published q-value; every other q-value is
BH across the rows of one kind (the four trained models, the four random models of one seed, or
the five controls) in one region, similarity type and *k*.

Results (`results/tests/untrained_models/model_level_untrained_models.tsv`, run on 2026-12-17;
seed 0 reproduces the first run of 2026-12-14 exactly). Spearman similarity; for the random models
the mean enrichment over the five seeds [lowest–highest], the number of seeds with q < 0.05, and
the share of the trained model's excess over chance that the random model keeps,
(random − 1)/(trained − 1), mean [lowest–highest]:

| Region, *k* | Model | Trained (p) | Random, 5 seeds | q < 0.05 | Excess kept |
|---|---|---|---|---|---|
| Whole cortex, 25 | BLOOMZ-3B | 1.188 (0.0002) | 1.140 [1.097–1.173] | 4 of 5 | 74% [52–92%] |
| | Gemma 2 2B | 1.183 (0.0001) | 1.124 [1.088–1.160] | 4 of 5 | 68% [48–87%] |
| | DINOv2 ViT-S/14 | 1.239 (0.0001) | 1.054 [1.020–1.105] | 1 of 5 | 22% [8–44%] |
| | ViT-S/16 ImageNet-21K | 1.213 (0.0001) | 1.018 [1.002–1.045] | 0 of 5 | 8% [1–21%] |
| Whole cortex, 125 | BLOOMZ-3B | 1.080 (0.0001) | 1.033 [1.021–1.044] | 4 of 5 | 42% [26–55%] |
| | Gemma 2 2B | 1.088 (0.0001) | 1.039 [1.036–1.042] | 5 of 5 | 45% [41–47%] |
| | DINOv2 ViT-S/14 | 1.067 (0.0001) | 1.024 [1.017–1.029] | 5 of 5 | 35% [25–43%] |
| | ViT-S/16 ImageNet-21K | 1.047 (0.0001) | 1.028 [1.023–1.034] | 5 of 5 | 60% [48–72%] |
| Visual region, 25 | BLOOMZ-3B | 1.560 (0.0001) | 1.212 [1.183–1.237] | 5 of 5 | 38% [33–42%] |
| | Gemma 2 2B | 1.418 (0.0001) | 1.155 [1.117–1.193] | 5 of 5 | 37% [28–46%] |
| | DINOv2 ViT-S/14 | 1.449 (0.0001) | 1.051 [1.018–1.076] | 0 of 5 | 11% [4–17%] |
| | ViT-S/16 ImageNet-21K | 1.451 (0.0001) | 1.081 [1.064–1.101] | 2 of 5 | 18% [14–22%] |
| Visual region, 125 | BLOOMZ-3B | 1.222 (0.0001) | 1.079 [1.075–1.084] | 5 of 5 | 36% [34–38%] |
| | Gemma 2 2B | 1.205 (0.0001) | 1.068 [1.063–1.075] | 5 of 5 | 33% [31–37%] |
| | DINOv2 ViT-S/14 | 1.160 (0.0001) | 1.044 [1.036–1.053] | 5 of 5 | 27% [23–33%] |
| | ViT-S/16 ImageNet-21K | 1.136 (0.0001) | 1.052 [1.049–1.057] | 5 of 5 | 38% [36–42%] |

- **Seeds.** The random level varies between seeds, most for the language models at *k* = 25
  (excess kept 48–92%). Seed 0, the first run, was among the lowest: the language models keep
  about 70% of the trained excess in the whole cortex at *k* = 25, not about half.
- **Vision models.** In the whole cortex at *k* = 25 the random vision models are close to chance
  (8% and 22% of the trained excess; one seed of DINOv2 has q < 0.05): their alignment needs
  training. In the visual region they keep 11% and 18%.
- **Language models.** In the whole cortex at *k* = 25 the random language models keep 68–74% of
  the trained excess, significant after correction in 4 of 5 seeds. In the visual region they keep
  less, 37–38%: there the trained language models are far above their random versions (1.56 and
  1.42 against 1.21 and 1.16).
- **Language region.** Trained and random models alike are near chance (Spearman enrichment
  0.93–1.10 at *k* = 25 and 125; the only trained model with p < 0.05 is DINOv2 at *k* = 125,
  1.021, p = 0.014); the share of the excess is not meaningful there.
- ***k* = 125.** Every random model is above chance in the whole cortex and in the visual region
  in at least 4 of 5 seeds, with 27–60% of the trained excess.
- **Cosine and Pearson similarity** give the same picture: in the whole cortex at *k* = 25 the
  random language models keep 50–71% on average, the random vision models 6–22%.
- **Stimulus controls.** At *k* = 25 no control is significant after correction in the whole cortex
  or the visual region under any similarity type, except the low-resolution pixels in the visual
  region under Pearson similarity (1.125); the colour histogram is significant in the language
  region under Spearman similarity (1.122), where the trained models are at chance. At *k* = 125
  every control is weakly above chance in the visual region (1.019–1.045, q < 0.05 under at least
  two similarity types each), and none in the whole cortex except the colour histogram under
  Pearson similarity (1.045). Caption length and simple image properties therefore do not
  reproduce the whole-cortex alignment at *k* = 25, which the random language models largely do.
- At *k* = 5 no test is informative: the trained models themselves are mostly not significant.

The trained models align better than their random versions in every seed at *k* ≥ 25 in the
whole cortex and the visual region. Most of the language models' whole-cortex alignment at
*k* = 25 is reproduced without training; caption length does not explain it, and what a random
language model keeps, which tokens a caption contains, is the likely source (not tested).

### Dependence between the models of a family

Within one Benjamini-Hochberg family every model is tested against the same brain matrix with the
same 10,000 relabellings (section 2: one stream, shared by the models, the similarity types, the
*k* and the two measures of a dataset), and the models resemble one another. Their tests are
therefore dependent: a count such as "24 of 24 models" is not 24 independent confirmations. The
additional test `model_dependence` measures this for every family of the Spearman similarity
(whole cortex): the main run, Narratives without the two Shapes tasks, and each depth of the
layer-depth test.

For each family it builds the table of null scores, relabellings × models: the sums of common
neighbours saved by the main workflow, or the RSA coefficients, which the workflow does not save
and which are recomputed with the same stream. Row *r* holds what every model scores under the
same relabelling *r*. From it:

- **correlation between models**: the Pearson correlation, over the relabellings, between the null
  scores of each pair of models;
- **one test per family**: the median (and the mean) of the models' observed scores against the
  same statistic in each relabelling, with the pipeline's upper-tail p-value (section 2). It uses
  the family once, whatever the dependence;
- **null of the counts**: the scores of each relabelling are taken in turn as if observed; each
  model's p-value is the share of its own null scores at least as large, and the models with
  p < 0.05, and with q < 0.05 after BH, are counted. The share of relabellings whose count
  reaches the observed one is a p-value for the count. Here a relabelling's p-value is its rank
  among the model's own *N* null scores divided by *N* (itself included), not (*b* + 1)/(*N* + 1);
  the two differ by less than 0.0001;
- **Simes p-value** of the family, the smallest BH q-value: a test of "no model is aligned" that
  stays valid under positive dependence.

The per-model p-values of the families on all stimuli are the published ones; the test checks
that each equals the p-value of these nulls and stops otherwise. Relabelled RSA coefficients
equal to the observed one count as at least as large, as in the pipeline (section 6, "Ties in
the RSA test").

The nulls were also checked against the pipeline directly. The saved nearest-neighbour nulls of
two Caption Scene language models (all three *k*) and one vision model (*k* = 25), recomputed
from the embeddings with the configured seed, are equal in all 10,000 relabellings, which
confirms that every model, *k* and measure of a dataset gets the same permutations. The
recomputed RSA nulls reproduce the published null mean and SD of all 100 final-layer tests. On
Narratives without the Shapes tasks, the nearest-neighbour results equal the table of the Shapes
checks (`results/tests/shapes_checks/nearest_neighbours/`) and the RSA p-values equal those of
the dependency checks (`results/tests/narratives_dependencies/model_level_leave_out.tsv`).

Spearman similarity, final layer. *r*: median correlation between the null scores of two models;
"count" columns: observed number of models and, in parentheses, the share of relabellings with at
least as many:

| Family | Models | *r* (range) | Median score: p | Mean score: p | p < 0.05 | q < 0.05 | Simes p |
|---|---|---|---|---|---|---|---|
| Caption Scene, neighbours *k* = 5 | 38 | 0.34 (0.09–0.84) | 0.023 | 0.012 | 12 (0.031) | 0 | 0.13 |
| Caption Scene, neighbours *k* = 25 | 38 | 0.39 (0.11–0.88) | 0.0001 | 0.0001 | 38 (0) | 38 (0) | 0.0003 |
| Caption Scene, neighbours *k* = 125 | 38 | 0.33 (0.04–0.96) | 0.0001 | 0.0001 | 38 (0) | 38 (0) | 0.0001 |
| Caption Scene, RSA | 38 | 0.23 (−0.15–0.97) | 0.059 | 0.052 | 9 (0.058) | 2 (0.021) | 0.011 |
| NSD, neighbours *k* = 5 | 14 | 0.50 (0.38–0.77) | 0.64 | 0.58 | 0 | 0 | 0.93 |
| NSD, neighbours *k* = 25 | 14 | 0.64 (0.55–0.82) | 0.40 | 0.38 | 0 | 0 | 0.53 |
| NSD, neighbours *k* = 125 | 14 | 0.49 (0.34–0.82) | 0.39 | 0.45 | 0 | 0 | 0.76 |
| NSD, RSA | 14 | 0.23 (0.01–0.80) | 0.021 | 0.076 | 4 (0.042) | 0 | 0.12 |
| Narratives, neighbours *k* = 5 | 24 | 0.72 (0.28–0.98) | 0.0007 | 0.0006 | 23 (0.0017) | 23 (0.0016) | 0.0024 |
| Narratives without Shapes, neighbours *k* = 5 | 24 | 0.71 (0.26–0.99) | 0.011 | 0.0092 | 17 (0.014) | 14 (0.012) | 0.026 |
| Narratives, RSA | 24 | 0.90 (0.52–1.00) | 0.0004 | 0.0004 | 24 (0.0069) | 24 (0.0069) | 0.0007 |
| Narratives without Shapes, RSA | 24 | 0.71 (0.15–1.00) | 0.080 | 0.068 | 7 (0.062) | 0 | 0.11 |
| Nature Stories, neighbours *k* = 3 | 24 | 0.62 (0.09–0.94) | 0.021 | 0.0081 | 12 (0.012) | 3 (0.013) | 0.0048 |
| Nature Stories, RSA | 24 | 0.80 (0.18–0.99) | 0.12 | 0.11 | 7 (0.064) | 1 (0.026) | 0.012 |

- **The models are strongly dependent.** Among the language models the median correlation is
  0.62–0.90 (0.65–0.77 on Caption Scene); among the vision models 0.22–0.64; between a language
  and a vision model on Caption Scene 0.12–0.28. The whole table of null scores of a family is
  close to one test repeated, more so for the story datasets and for the RSA.
- **Under the null the counts are all-or-nothing.** At least one model has p < 0.05 in 14–49% of
  the relabellings, but at least one has q < 0.05 in only 1.9–4.2%: BH keeps its level under this
  dependence. When a relabelling is significant for one model it is often significant for many:
  on Narratives all 24 RSA tests have q < 0.05 in 0.69% of the relabellings, far more often than
  24 independent tests would.
- **One test per family gives the evidence without the count.** The median score is above its null
  for the Caption Scene neighbours at *k* = 25 and 125 (p = 0.0001, the smallest possible), the
  Narratives neighbours (p = 0.0007; 0.011 without Shapes), the Nature Stories neighbours
  (p = 0.021) and the Narratives RSA (p = 0.0004; 0.080 without Shapes). It is not for the Caption
  Scene RSA (0.059), the Nature Stories RSA (0.12) or the NSD neighbours; for the NSD RSA the
  median (0.021) and the mean (0.076) disagree and no model has q < 0.05.
- **Without the Shapes tasks** the 14 Narratives models with q < 0.05 (17 with p < 0.05) are
  reached by 1.2% (1.4%) of the relabellings; every model's enrichment falls by 0.08–0.24
  (median 1.57 to 1.37).
- **Intermediate depths** (0.25, 0.50, 0.67, 0.75; language models): the median-score test of the
  neighbours gives p = 0.0003–0.0004 on Narratives and 0.0025–0.010 on Nature Stories; of the RSA,
  0.0002–0.0006 on Narratives and 0.042–0.079 on Nature Stories. The correlations between models
  are as high as at the final layer (medians 0.68–0.80 for the neighbours, 0.78–0.94 for the RSA).

Every family, with the per-model null means and SDs, is in the test's tables
([additional-tests guide](../guides/additional_tests.md), section 10). Numbers from the run of
2026-12-15, after the RSA results were recomputed with ties counted.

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

### 2026-12-14 19:20 — dependence between the models of a family

Section 8: new subsection on the additional test `model_dependence`: the correlations between the
models' null scores over the shared relabellings, one test per family (median and mean score), the
null of the numbers of significant models and the Simes p-value, for every family of the Spearman
similarity.

### 2026-12-15 06:30 — ties in the RSA test

Section 6: new paragraph "Ties in the RSA test". Until this date the RSA script compared the
relabelled and the observed coefficient exactly, so a relabelling whose coefficient equals the
observed one was counted or not according to floating-point rounding, although the p-value is
defined with ties included. It now counts them (tolerance 10⁻¹²). The RSA test of Narratives and
Nature Stories was recomputed in the main run and in the four runs of the layer-depth test;
coefficients, null means and null SDs are unchanged. Model level: only Nature Stories p-values
changed, in 27 of the 144 tests of the main run and 118 of the 576 of the depth runs, by at
most 0.0004; in none of the 30 Benjamini-Hochberg families (5 runs × 2 regions × 3 similarity
types) did the number of models with p < 0.05 or q < 0.05 change. Concept level: most p-values
of both datasets rose, by up to 0.016 on Nature Stories and 0.006 on Narratives (main run:
1489 of 1584 and 1959 of 2592 tests). The RSA test of Caption Scene and NSD was not recomputed:
at model level their coefficients cannot tie in practice (the `model_dependence` test confirms
that the published Spearman-similarity p-values equal those of the recomputed null); at concept
level a few p-values may be 0.0001 too small. Section 8, dependence between the models of a
family: the test now requires the published RSA p-values to equal the recomputed ones; of its
numbers only p-values of Nature Stories RSA moved (the table of that subsection is unchanged at
the digits shown). The files as they were are in
`results/archive/2026-12-15_rsa_before_tie_correction/`.

### 2026-12-15 06:40 — ties in the duration and length test

Section 6, "Ties in the RSA test": the duration and length test now counts relabelled
coefficients equal to the observed one with the same constant (one of its four comparisons
already did). Only the p-values of the association between a model's geometry and story
duration moved: 31 of 144 by at most 0.0003 on the two story datasets, 5 of 72 by 0.0001 on
Narratives without the Shapes tasks. No count of models with p < 0.05 or q < 0.05 changed and
no number of section 8 ("Duration and length") changed.

### 2026-12-15 06:57 — the similarity-type test uses the same tie tolerance

Section 6, "Ties in the RSA test": the similarity-type test is added to the tests that use
`RSA_TIE_TOLERANCE`. It already subtracted the same value, written as a number in its script;
no result changed.

### 2026-12-15 07:35 — RSA test of Caption Scene and NSD recomputed

Section 6, "Ties in the RSA test": the RSA test of Caption Scene and NSD, which the entry of
06:30 left as it was, has been recomputed too (312 tests, whole brain, language and vision
regions), so every RSA output of the project now comes from the script that counts ties. As
expected, no model-level count or p-value changed. At concept level 105 of the 312,000 tests
have one more relabelling counted (p-value 0.0001 higher); none crosses p = 0.05. The summary
tables and the figures are the same as before, byte for byte, and no number of this page
changed.

### 2026-12-15 09:50 — counting ties changes no count of significant results

Section 6, "Ties in the RSA test": new sentence stating that the tie correction moves no test
across p = 0.05 or q = 0.05, checked on all 75 RSA families of the main run and the layer-depth
runs (q-values recomputed with Benjamini-Hochberg from the old and the new p-values) and on the
tables of the additional tests. The counts and coefficients that other documents report from
these results are therefore the same before and after the correction.

### 2026-12-15 10:08 — dependence test: checks of the nulls, count-null p-value

Section 8, "Dependence between the models of a family": new paragraph on how the nulls were
checked against the pipeline (the shared permutations, the RSA null means and SDs, agreement
with the Shapes checks and the dependency checks), and a note that the null of the counts uses
rank/*N* as a relabelling's p-value. These facts were only in the test's written report, which
was deleted. The table is from the run of 2026-12-15, after the tie correction; its values are
the same as in the run of 2026-12-14 at the printed precision.

### 2026-12-15 15:10 — what else sets the Shapes tasks apart

Section 8, "Dependencies between the Narratives tasks": new block "What else sets the Shapes tasks
apart" (time window and ISC on the story window, participants and prior viewing, acquisition, ISC
profile on the whole scan and on the story window), from the four new rules of the Shapes checks.
The text no longer says that what sets the Shapes tasks apart in the brain was not tested, and
"Taken together" now says that the distance on the brain side cannot be attributed to content
alone.

### 2026-12-15 15:15 — 1.52 s TR of `milkywaysynonyms` in the duration controls

Section 8, "Duration and length": the 17 `milkywaysynonyms` scans have a TR of 1.52 s, not 1.5 s,
and the duration controls now use it (the story is 7.52 min instead of 7.43 min). Changed numbers,
old → new: Narratives ρ controlling for duration 0.424 / 0.468 / 0.549 → 0.423 / 0.467 / 0.549,
still 24 / 24 / 24 models with q < 0.05; brain-duration p ≥ 0.79 → ≥ 0.80; mean ISC with duration
ρ = 0.18, p = 0.48 → ρ = 0.17, p = 0.50. Without the Shapes tasks: ρ controlling for duration
0.029 / 0.038 / 0.167 → 0.028 / 0.037 / 0.166; brain-duration ρ −0.097 / −0.165 / −0.123 →
−0.100 / −0.168 / −0.128, p ≥ 0.73 → ≥ 0.74; mean ISC with duration ρ = 0.28, p = 0.30 →
ρ = 0.27, p = 0.32; models with uncorrected model-duration p < 0.05: 4 → 2 (none after
correction). Nature Stories is unchanged.

### 2026-12-15 15:45 — story window: the release's 6-volume trim and two Milky Way subjects

Section 8, "What else sets the Shapes tasks apart": the story-window ISC keeps the first 6 volumes
of the story, which the release's own ISC code drops; and in two Milky Way scans the story starts
4–5 volumes before the window that `event_meta.json` gives for the task. Both found while checking
the collaborator's summary against the release's events files and code.

### 2026-12-16 18:15 — families of the regional summary table

Section 5: the correction used by the new `regional_alignment_summary.tsv` (within each model
class, on both the whole cortex and the region), and why its whole-cortex counts differ from the
whole-cortex summary.

### 2026-12-16 21:00 — figures drawn at their printed size

Section 7, "Layout": the figures were drawn far larger than they are printed (the model plots
grew with the number of models, up to about 72 × 18 cm, and were printed about a fifth of that
size), so their text printed at about 2 pt. Every figure is now drawn at its printed width, with
7-pt text, and saved as PDF as well as PNG; the screen-only heatmaps keep their size. The legend
moved below the plot, which removed the empty quarter of the y-range kept for it; the error in
the y-labels moved to a second line, the model names became vertical and the family names
alternate between two rows.

### 2026-12-17 10:30 — models with random weights: seeds, regions, stimulus controls

Section 8, "Models with random weights": the test now has five seeds per model, the visual and
language regions, and five stimulus controls (caption lengths, low-resolution pixels, luminance,
colour histogram), with the neighbour rule for single-number features and the q-value families
described. The first run's table stays, since the extended run reproduces it.

### 2026-12-17 12:30 — same x-axis spacing in every figure; legend on the right where it fits

Layout: every plot with models or tasks on the x-axis now has the same label spacing (3.6 mm)
and axes height (31 mm), instead of a fixed 190 × 85 mm figure whatever the number of models,
which put the labels 4.6 mm apart on Caption Scene and 7.4 mm on the story datasets; figures are
cropped to their content. The legend moves to the right of the axes when the figure still fits
the 160-mm text width, and stays below otherwise. Text at the data is 4 pt. The earlier text
called 7 pt the journal's minimum; its guide for authors gives no minimum.

### 2026-12-17 15:30 — models with random weights: results of the extended run

Section 8, "Models with random weights": the seed-0 table is replaced by the results of the five
seeds in the whole cortex and the visual region, with the language region, the other similarity
types and the stimulus controls summarised. Over five seeds the random language models keep
about 70% of the trained excess in the whole cortex at *k* = 25, more than the "about half" of
seed 0.

### 2026-12-17 15:30 — Shorter label for the RSA null line

The dashed line of the RSA plots was labelled "Null expectation (no rank correlation)"; that label
made the Narratives and Nature Stories RSA figures wider than the 160-mm text width with the legend
on the right, so their legend went below the axes. It is now "Null expectation (ρ = 0)"
(`SPEARMAN_NULL_LABEL` in `libraries/visualisation_utils.py`), and the legend of every story-dataset
plot is on the right. Only the plot rules were rerun.

### 2026-12-18 11:55 — figure text at 5 pt

Section 7, "Layout": the text of every figure is 5 pt instead of 7 pt (`FONT_SIZE`), because the
model names, family names and legends looked too large next to the 10-pt text of the manuscript.
The text at the data stays 4 pt and the label spacing 3.6 mm; the figures get shorter.
