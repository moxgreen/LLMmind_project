# Dependence between the tests of one Benjamini-Hochberg family: numbers from the existing results

> *Written with AI assistance (Claude Code). See [`docs/AI_USAGE.md`](../../../docs/AI_USAGE.md).*

Standalone report. Everything is for the **Spearman similarity** and the **whole cortex**; "final
layer" is the main run. R = 10,000 relabellings, seed 37, so the smallest possible p-value (the
"floor") is 1/10001 = 0.00009999, printed below as 0.0001. p- and q-values are given with three
significant digits (trailing zeros dropped).

**Two deviations from the instructions, both decided in this session by the person who relayed the request:**
(1) the script and its outputs are not in a top-level `dependence_check/` folder but in the
project's own structure, as a new "additional test" (`model_dependence`); (2) two small helper
functions were moved into shared libraries so that no code is duplicated (two existing scripts now
import them; their outputs were re-checked and are byte-identical). No GPU was used and this
session made no commit.

**Update of 2026-12-15, at the same person's request.** The first version of this report
(2026-12-14) found that the RSA test counted a relabelled coefficient equal to the observed one,
or not, according to floating-point rounding (section 2, point 4). This was corrected in the
pipeline, and the RSA test of Narratives and Nature Stories was recomputed (main run and the four
intermediate depths). Only Nature Stories RSA p-values changed, by at most 0.0004 over all
similarity types and brain regions (0.0003 in the families of this report); no count of models
with p < 0.05 or q < 0.05 changed in any family. In this report, 11 of the 24 per-model p-values
of table f) Nature Stories RSA moved by 0.0001–0.0003 (5 rows change at the printed precision),
and two entries of section 3.1 change in the last digit (Nature Stories RSA median p, 0.157 to
0.158; depth 0.67 max p, 0.338 to 0.339). Every other number is as on 2026-12-14. The previous
files were archived and then deleted on 2026-12-15, since no count of significant results
differs between them and the current ones.

Names used in the results: datasets `caption_scene` (Caption-Scene), `nsd_data` (NSD),
`narratives`, `nature_stories`; the Narratives tasks and the Nature Stories stories are "units"
(the column is `concept`); RSA is `spearman_alignment`; the nearest-neighbour (NN) test is
"alignment score"; model names are given exactly as in the results (`bloom_*`, `gemma*`,
`openllama_*` are the 24 language models; `clip_*`, `dinov2_*`, `i21k_*` the 14 vision
models).

## 1. Where the results are

Project root: `/home/molinerislab/LLMmind/LLMmind_project` (a Snakemake workflow; code in
`workflow/`, settings in `config/config.yaml`, outputs in `results/`).

Git: branch `main`, HEAD `992244a` (2026-12-14 19:00). `results/` is git-ignored, so **the results
are not tied to a commit**; by file dates the main run is of 2026-11-25, the intermediate-depth
runs of 2026-11-27 and 2026-11-30, the checks without the Shapes tasks of 2026-12-14; the RSA
files of Narratives and Nature Stories, in the main run and at every depth, are of 2026-12-15
(recomputed after the tie correction, which is an uncommitted change). HEAD already
contains the new test (the project's developer committed the working tree while this session was
running); the final version of the script and the documentation of the test are uncommitted
changes on top of it.

| What | File | Format |
|---|---|---|
| NN test, per model (all datasets, similarities, k) | `results/tsv_summaries/all_model_brain_alignment_scores.tsv` | long TSV: `dataset, stimuli_type, similarity_type, number_of_neighbours, model, statistic, value`; statistics used here: `observed_average_number_of_common_neighbours`, `number_of_concepts`, `observed_average_alignment_score`, `empirical_null_mean_alignment_score`, `model_level_empirical_p_value`, `model_level_number_of_null_scores_at_least_as_large` |
| RSA test, per model | `results/tsv_summaries/all_spearman_alignment_scores.tsv` | long TSV: `dataset, stimuli_type, similarity_type, model, statistic, value`; statistics: `observed_spearman_coefficient`, `empirical_null_mean_spearman_coefficient`, `empirical_null_standard_deviation_spearman_coefficient`, `number_of_null_scores_at_least_as_large`, `empirical_upper_tail_p_value`, `number_of_pairs`, `number_of_concepts`, `number_of_relabellings` |
| NN null, per relabelling | `results/alignment_scores/relabelled_common_neighbours/dataset-<dataset>_model-<model>-<language or vision>_brain_<similarity>-relabelled_common_neighbours.parquet` | Parquet, one row per (relabelling, unit, k): `shuffle_id, model, concept, number_of_neighbours, common_neighbours`; 4338 files, 43 GB |
| Model embeddings / brain matrix | `results/<language or vision>_models/<dataset>/embeddings/<model>_embeddings.parquet`; `results/mind/<dataset>/isc_dataframe.parquet` | Parquet, one row per unit |
| Intermediate depths | `results/tests/layer_depth/depth_<25, 50, 67, 75>/results/...` | the same tree and file names as the main run, for the 24 language models on `narratives` and `nature_stories` |
| NN test without the Shapes tasks (existing) | `results/tests/shapes_checks/nearest_neighbours/model_level_nearest_neighbours.tsv`, `summary_nearest_neighbours.tsv` | TSV, one row per model / per check |
| **New, this report** | `results/tests/model_dependence/model_level_model_dependence.tsv` (736 rows), `summary_model_dependence.tsv` (30 families), `null_correlations.tsv` | TSV; code in `workflow/additional_tests/model_dependence/` |

q-values are not stored in the summary tables: the plotting scripts compute them with
`benjamini_hochberg()` (`workflow/libraries/compute_statistics.py`, line 11) across the models of
one dataset, similarity and k (`model_level_significance()`, same file, line 105). The q-values
below are computed with the same function from the published p-values.

## 2. What the relabelling test saved; the seed; the same sequence for all models

**Settings.** `config/config.yaml`, lines 10-11: `number_of_relabellings: 10000`,
`random_seed: 37`; read in `workflow/Snakefile`, lines 39-40, and passed to both tests
(`workflow/llm_mind_alignment/Snakefile`, lines 55-56 and 68-69;
`workflow/spearman_alignment/Snakefile`, lines 28-29 and 43-44).

**The sequence.** Both tests create one generator, `np.random.default_rng(random_seed)`, and draw
`rng.permutation(n)` once per relabelling, in order, and nothing else:

- NN: `workflow/libraries/compute_relabelled_alignment.py`,
  `compute_relabelled_common_neighbours_for_all_k()` (line 91): generator at line 118, permutation
  at line 121; the same permutation is used for every k of the dataset (loop at line 129). The
  model's neighbour lists are relabelled, the brain side stays fixed.
- RSA: `workflow/spearman_alignment/scripts/compute_spearman_alignment_with_empirical_p_value.py`:
  generator at line 174, permutation at line 177; the model's rank matrix is relabelled in rows
  and columns together (lines 179-182).

So, **yes**: relabelling number r is the same permutation of the n units for every model, every
similarity type, every k, and for NN and RSA alike, within a dataset (it depends only on the seed
and on n). I verified this directly rather than from the code alone: the saved NN nulls of two
Caption-Scene language models (all three k) and of one vision model (k = 25) were recomputed from
the embeddings with seed 37 and are equal in all 10,000 relabellings; and the RSA nulls recomputed
here with the same stream reproduce, for all 100 final-layer model tests, the published null mean
and null SD to all printed digits and the published p-values (since the correction of point 4
below, exactly). The
intermediate-depth runs use the same seed and the same n, hence the same permutations as the final
layer.

**What was saved.**

- NN: the full null, per relabelling, unit and k (the Parquet files of section 1; written by
  `write_relabelled_common_neighbours()`, same library, line 233). The model-level test sums the
  common neighbours over the units, in the data and in each relabelling
  (`workflow/libraries/aggregate_alignment_scores.py`, `compute_model_level_empirical_p_value()`,
  line 158; the comparison `null >= observed` is at line 195), and
  p = (b + 1)/(R + 1) (`compute_statistics.py`, line 8). The summary table keeps the observed
  score, the null mean, b and p; **the null SD is not in the summary table** (computed here from
  the saved nulls).
- RSA: **the null coefficients are not saved**, only their mean, SD and the number b of null
  coefficients >= the observed one (script above, lines 167-169 and 190-192). They were recomputed
  here (section "How each number was obtained").

**Where the code differs from what the request assumed, or adds to it.**

1. On Caption-Scene the BH family is the **38 models together** (24 language + 14 vision), not
   one family per modality.
2. The NN test statistic is the integer total of common neighbours over the units; ties with the
   observed total count as "at least as large". The "statistic" column below is the mean alignment
   score = total/(n k); enrichment = observed/null mean. Chance level is about k/(n - 1).
3. Sizes: Caption-Scene and NSD n = 1000 stimuli, k = 5, 25, 125; Narratives n = 18 tasks,
   k = 5; Nature Stories n = 11 stories, k = 3. The intermediate depths exist only for the 24
   language models on Narratives and Nature Stories.
4. RSA ties. With few units the coefficient of a relabelling can equal the observed one exactly
   (Nature Stories has only 55 pairs). Until 2026-12-15 the pipeline compared floating-point dot
   products exactly, so such a tie was counted or not according to rounding: on Nature Stories
   (final layer) 15 of the 24 models had such ties, at most 3 per model, 19 in all, of which the
   pipeline counted 5; none on Narratives with 18 tasks. Since the correction a relabelled
   coefficient within 1e-12 of the observed one counts as "at least as large"
   (`RSA_TIE_TOLERANCE` in `workflow/libraries/relabelled_rsa.py`; equal coefficients differ by
   about 1e-16, different ones by at least 1.8e-5 with 55 pairs), in the pipeline and in every
   p-value computed here. The per-model p-values of the families on all units are the
   **published** ones, and the script stops unless each equals the p-value of the null it
   recomputes.
5. Without the two Shapes tasks (`shapesphysical`, `shapessocial`) nothing was saved by the main
   run: neighbours and ranks are recomputed among the 16 remaining tasks and the 10,000
   permutations are those of n = 16 from the same seed (again the same for all models). The NN
   part reproduces the existing table `results/tests/shapes_checks/nearest_neighbours/` exactly.

## 3. Per-model tables and family summaries

### 3.1 One row per family

Families a-g are those requested; the last eight rows (RSA at the intermediate depths) were not
requested and come for free. "p at floor" = number of models with p = 1/10001. Simes
p = min over i of M p_(i)/i (it equals the smallest BH q-value). The last column is the median
(min-max) over the models of the **enrichment** for NN families and of the **RSA coefficient** for
RSA families.

| family | models | min p | median p | max p | p at floor | p < 0.05 | q < 0.05 | Simes p | median (min–max) |
|---|---|---|---|---|---|---|---|---|---|
| a) Caption-Scene NN k=5 | 38 | 0.0066 | 0.0848 | 0.438 | 0 | 12 | 0 | 0.127 | 1.3228 (1.0428–1.6009) |
| a) Caption-Scene NN k=25 | 38 | 0.0001 | 0.00025 | 0.004 | 15 | 38 | 38 | 0.000253 | 1.1697 (1.1302–1.2388) |
| a) Caption-Scene NN k=125 | 38 | 0.0001 | 0.0001 | 0.0003 | 36 | 38 | 38 | 0.000106 | 1.0847 (1.0379–1.1051) |
| b) NSD NN k=5 | 14 | 0.118 | 0.626 | 0.945 | 0 | 0 | 0 | 0.928 | 0.9412 (0.6813–1.2843) |
| b) NSD NN k=25 | 14 | 0.0793 | 0.419 | 0.847 | 0 | 0 | 0 | 0.534 | 1.0096 (0.9544–1.0669) |
| b) NSD NN k=125 | 14 | 0.166 | 0.425 | 0.823 | 0 | 0 | 0 | 0.758 | 1.0019 (0.9911–1.0097) |
| c) Narratives NN k=5, 18 tasks | 24 | 0.0003 | 0.0025 | 0.0602 | 0 | 23 | 23 | 0.0024 | 1.5705 (1.3235–1.7409) |
| d) Narratives NN k=5, 16 tasks (no Shapes) | 24 | 0.0034 | 0.0227 | 0.139 | 0 | 17 | 14 | 0.0257 | 1.3688 (1.2005–1.5001) |
| e) Nature Stories NN k=3 | 24 | 0.0002 | 0.05 | 0.679 | 0 | 12 | 3 | 0.0048 | 1.5210 (0.9139–2.1270) |
| f) Caption-Scene RSA | 38 | 0.0003 | 0.125 | 0.954 | 0 | 9 | 2 | 0.0114 | 0.0122 (-0.0122–0.0275) |
| f) NSD RSA | 14 | 0.0114 | 0.12 | 0.786 | 0 | 4 | 0 | 0.121 | 0.0044 (-0.0042–0.0074) |
| f) Narratives RSA, 18 tasks | 24 | 0.0001 | 0.00095 | 0.036 | 2 | 24 | 24 | 0.000686 | 0.5494 (0.3170–0.6176) |
| f) Narratives RSA, 16 tasks (no Shapes) | 24 | 0.0123 | 0.115 | 0.543 | 0 | 7 | 0 | 0.11 | 0.1548 (-0.0329–0.2828) |
| f) Nature Stories RSA | 24 | 0.0005 | 0.158 | 0.839 | 0 | 7 | 1 | 0.012 | 0.1969 (-0.1615–0.4991) |
| g) Narratives NN k=5, depth 0.25 | 24 | 0.0002 | 0.0006 | 0.0077 | 0 | 24 | 24 | 0.001 | 1.7071 (1.4755–1.7835) |
| g) Narratives NN k=5, depth 0.50 | 24 | 0.0002 | 0.00045 | 0.0038 | 0 | 24 | 24 | 0.0008 | 1.7062 (1.5158–1.8221) |
| g) Narratives NN k=5, depth 0.67 | 24 | 0.0002 | 0.0004 | 0.0185 | 0 | 24 | 24 | 0.000738 | 1.7255 (1.4024–1.8557) |
| g) Narratives NN k=5, depth 0.75 | 24 | 0.0002 | 0.0006 | 0.0039 | 0 | 24 | 24 | 0.00109 | 1.6685 (1.5132–1.8921) |
| g) Nature Stories NN k=3, depth 0.25 | 24 | 0.0005 | 0.0093 | 0.0958 | 0 | 23 | 18 | 0.006 | 1.7201 (1.4185–2.0238) |
| g) Nature Stories NN k=3, depth 0.50 | 24 | 0.0008 | 0.0239 | 0.171 | 0 | 17 | 14 | 0.0192 | 1.6171 (1.3169–1.9244) |
| g) Nature Stories NN k=3, depth 0.67 | 24 | 0.0002 | 0.0243 | 0.0963 | 0 | 20 | 13 | 0.0048 | 1.6168 (1.4155–2.1258) |
| g) Nature Stories NN k=3, depth 0.75 | 24 | 0.0029 | 0.0215 | 0.28 | 0 | 17 | 15 | 0.0271 | 1.6190 (1.2127–1.8224) |
| Narratives RSA, depth 0.25 | 24 | 0.0003 | 0.0013 | 0.0091 | 0 | 24 | 24 | 0.0014 | 0.5449 (0.4463–0.6038) |
| Narratives RSA, depth 0.50 | 24 | 0.0002 | 0.0004 | 0.0048 | 0 | 24 | 24 | 0.000738 | 0.5498 (0.5046–0.6008) |
| Narratives RSA, depth 0.67 | 24 | 0.0001 | 0.0003 | 0.0022 | 1 | 24 | 24 | 0.000514 | 0.5623 (0.4445–0.6297) |
| Narratives RSA, depth 0.75 | 24 | 0.0001 | 0.00035 | 0.0075 | 1 | 24 | 24 | 0.0006 | 0.5703 (0.4915–0.6160) |
| Nature Stories RSA, depth 0.25 | 24 | 0.0014 | 0.0594 | 0.62 | 0 | 10 | 1 | 0.0336 | 0.2477 (-0.0596–0.4551) |
| Nature Stories RSA, depth 0.50 | 24 | 0.0131 | 0.0978 | 0.272 | 0 | 5 | 0 | 0.167 | 0.2237 (0.0959–0.3338) |
| Nature Stories RSA, depth 0.67 | 24 | 0.0077 | 0.0849 | 0.339 | 0 | 5 | 0 | 0.154 | 0.2321 (0.0802–0.3950) |
| Nature Stories RSA, depth 0.75 | 24 | 0.0131 | 0.0982 | 0.246 | 0 | 7 | 0 | 0.0974 | 0.2214 (0.1294–0.3582) |

**Family d (Narratives NN, k = 5, without the Shapes tasks): confirmed.** 14 models have
q < 0.05 and 17 have p < 0.05. Relative to family c, the enrichment of every model decreases, by
between 0.084 and 0.244 (median decrease 0.203), i.e. the stated 0.08-0.24 holds; the median
enrichment goes from 1.5705 to 1.3688. The null mean rises from about 0.293 to about 0.333
(k/(n - 1) = 5/17 and 5/15) while the observed scores barely change, which is why the enrichment
falls.

### 3.2 Per-model tables

One table per family, sorted by p. "statistic" is the mean alignment score (NN) or the RSA
coefficient; "null mean" and "null SD" are the mean and the SD (n - 1 denominator) of the same
quantity over the 10,000 relabellings; q is BH within the table.

**a) Caption-Scene NN k=5**

| model | type | statistic | null mean | null SD | enrichment | p | q |
|---|---|---|---|---|---|---|---|
| clip_i21k_ft_l | vision | 0.008 | 0.005013 | 0.001094 | 1.5958 | 0.0066 | 0.127 |
| gemma3n_e2b | language | 0.008 | 0.004997 | 0.001078 | 1.6009 | 0.0069 | 0.127 |
| clip_i21k_ft_b | vision | 0.0078 | 0.005005 | 0.001082 | 1.5583 | 0.01 | 0.127 |
| i21k_l | vision | 0.0076 | 0.004989 | 0.001086 | 1.5235 | 0.0153 | 0.141 |
| openllama_13b | language | 0.0074 | 0.005004 | 0.001078 | 1.4787 | 0.0204 | 0.141 |
| openllama_3b | language | 0.0074 | 0.004999 | 0.001078 | 1.4804 | 0.0223 | 0.141 |
| bloom_7b1 | language | 0.0072 | 0.005004 | 0.001086 | 1.4390 | 0.0316 | 0.144 |
| gemma2_9b | language | 0.0072 | 0.004994 | 0.001089 | 1.4417 | 0.032 | 0.144 |
| gemma4_12b | language | 0.007 | 0.005001 | 0.001082 | 1.3999 | 0.0454 | 0.144 |
| gemma_2b | language | 0.007 | 0.005002 | 0.001088 | 1.3995 | 0.0463 | 0.144 |
| gemma3_27b | language | 0.007 | 0.004998 | 0.001076 | 1.4007 | 0.0467 | 0.144 |
| gemma3n_e4b | language | 0.007 | 0.005007 | 0.001085 | 1.3979 | 0.0471 | 0.144 |
| openllama_7b | language | 0.0068 | 0.005006 | 0.001079 | 1.3584 | 0.0635 | 0.144 |
| clip_h | vision | 0.0068 | 0.004991 | 0.001093 | 1.3624 | 0.0643 | 0.144 |
| gemma4_e4b | language | 0.0068 | 0.004998 | 0.001075 | 1.3605 | 0.0644 | 0.144 |
| gemma3_270m | language | 0.0068 | 0.005008 | 0.001084 | 1.3578 | 0.0647 | 0.144 |
| i21k_t | vision | 0.0068 | 0.005013 | 0.001084 | 1.3566 | 0.0651 | 0.144 |
| bloom_3b | language | 0.0068 | 0.00501 | 0.001096 | 1.3572 | 0.068 | 0.144 |
| gemma4_e2b | language | 0.0066 | 0.004991 | 0.001078 | 1.3223 | 0.0835 | 0.147 |
| dinov2_m | vision | 0.0066 | 0.004987 | 0.001083 | 1.3233 | 0.0861 | 0.147 |
| bloom_1b7 | language | 0.0066 | 0.004999 | 0.001076 | 1.3203 | 0.0874 | 0.147 |
| dinov2_g | vision | 0.0066 | 0.005007 | 0.001092 | 1.3181 | 0.0881 | 0.147 |
| dinov2_l | vision | 0.0066 | 0.005003 | 0.001096 | 1.3192 | 0.0889 | 0.147 |
| i21k_s | vision | 0.0064 | 0.00499 | 0.001069 | 1.2825 | 0.111 | 0.155 |
| gemma2_2b | language | 0.0064 | 0.004993 | 0.001086 | 1.2818 | 0.115 | 0.155 |
| gemma3_12b | language | 0.0064 | 0.004996 | 0.001083 | 1.2810 | 0.116 | 0.155 |
| gemma3_1b | language | 0.0064 | 0.004996 | 0.001083 | 1.2810 | 0.117 | 0.155 |
| i21k_b | vision | 0.0064 | 0.004983 | 0.001083 | 1.2843 | 0.117 | 0.155 |
| clip_l | vision | 0.0064 | 0.005007 | 0.001086 | 1.2781 | 0.12 | 0.155 |
| clip_i21k_ft_h | vision | 0.0064 | 0.005015 | 0.001091 | 1.2762 | 0.122 | 0.155 |
| gemma4_31b | language | 0.0062 | 0.004996 | 0.00107 | 1.2409 | 0.15 | 0.184 |
| gemma2_27b | language | 0.0062 | 0.005003 | 0.001081 | 1.2393 | 0.156 | 0.185 |
| bloom_1b1 | language | 0.006 | 0.004997 | 0.001096 | 1.2008 | 0.196 | 0.223 |
| gemma3_4b | language | 0.006 | 0.004991 | 0.001089 | 1.2023 | 0.2 | 0.223 |
| clip_b | vision | 0.0058 | 0.005002 | 0.001085 | 1.1596 | 0.247 | 0.263 |
| gemma_7b | language | 0.0058 | 0.005004 | 0.001069 | 1.1590 | 0.25 | 0.263 |
| bloom_560m | language | 0.0054 | 0.004997 | 0.001083 | 1.0807 | 0.374 | 0.384 |
| dinov2_s | vision | 0.0052 | 0.004987 | 0.001092 | 1.0428 | 0.438 | 0.438 |

**a) Caption-Scene NN k=25**

| model | type | statistic | null mean | null SD | enrichment | p | q |
|---|---|---|---|---|---|---|---|
| gemma2_2b | language | 0.0296 | 0.02501 | 0.001158 | 1.1833 | 0.0001 | 0.000253 |
| gemma2_9b | language | 0.02968 | 0.02501 | 0.001157 | 1.1865 | 0.0001 | 0.000253 |
| gemma3_4b | language | 0.0296 | 0.02502 | 0.001161 | 1.1830 | 0.0001 | 0.000253 |
| gemma3n_e4b | language | 0.0302 | 0.02503 | 0.00122 | 1.2065 | 0.0001 | 0.000253 |
| gemma4_e4b | language | 0.02932 | 0.02502 | 0.001155 | 1.1718 | 0.0001 | 0.000253 |
| clip_l | vision | 0.0298 | 0.02502 | 0.001149 | 1.1910 | 0.0001 | 0.000253 |
| clip_h | vision | 0.02972 | 0.025 | 0.001149 | 1.1886 | 0.0001 | 0.000253 |
| clip_i21k_ft_b | vision | 0.02988 | 0.02502 | 0.001146 | 1.1942 | 0.0001 | 0.000253 |
| clip_i21k_ft_h | vision | 0.02972 | 0.02503 | 0.001151 | 1.1875 | 0.0001 | 0.000253 |
| dinov2_s | vision | 0.031 | 0.02502 | 0.00116 | 1.2388 | 0.0001 | 0.000253 |
| dinov2_m | vision | 0.02956 | 0.02502 | 0.001153 | 1.1817 | 0.0001 | 0.000253 |
| dinov2_l | vision | 0.02956 | 0.02501 | 0.001153 | 1.1818 | 0.0001 | 0.000253 |
| i21k_s | vision | 0.03032 | 0.025 | 0.001154 | 1.2128 | 0.0001 | 0.000253 |
| i21k_b | vision | 0.03032 | 0.02503 | 0.001152 | 1.2113 | 0.0001 | 0.000253 |
| i21k_l | vision | 0.03012 | 0.02502 | 0.001149 | 1.2040 | 0.0001 | 0.000253 |
| bloom_3b | language | 0.02972 | 0.02502 | 0.001169 | 1.1879 | 0.0002 | 0.0004 |
| openllama_3b | language | 0.02944 | 0.02502 | 0.001162 | 1.1766 | 0.0002 | 0.0004 |
| clip_i21k_ft_l | vision | 0.02908 | 0.02502 | 0.001144 | 1.1625 | 0.0002 | 0.0004 |
| dinov2_g | vision | 0.0292 | 0.02501 | 0.001155 | 1.1677 | 0.0002 | 0.0004 |
| gemma_2b | language | 0.02948 | 0.02502 | 0.001211 | 1.1783 | 0.0003 | 0.00057 |
| bloom_1b7 | language | 0.02912 | 0.02501 | 0.001175 | 1.1644 | 0.0004 | 0.000661 |
| gemma4_31b | language | 0.02912 | 0.02502 | 0.001174 | 1.1640 | 0.0004 | 0.000661 |
| openllama_13b | language | 0.0292 | 0.02503 | 0.001164 | 1.1665 | 0.0004 | 0.000661 |
| gemma_7b | language | 0.02888 | 0.02502 | 0.001172 | 1.1544 | 0.0005 | 0.00076 |
| openllama_7b | language | 0.029 | 0.02502 | 0.001168 | 1.1589 | 0.0005 | 0.00076 |
| gemma3n_e2b | language | 0.02944 | 0.02502 | 0.001214 | 1.1766 | 0.0006 | 0.000877 |
| bloom_7b1 | language | 0.02888 | 0.02502 | 0.001166 | 1.1545 | 0.0007 | 0.000985 |
| gemma3_270m | language | 0.02876 | 0.02501 | 0.001155 | 1.1500 | 0.0008 | 0.00107 |
| gemma2_27b | language | 0.02876 | 0.02502 | 0.001187 | 1.1496 | 0.0009 | 0.00107 |
| gemma3_1b | language | 0.0288 | 0.02501 | 0.001169 | 1.1516 | 0.0009 | 0.00107 |
| gemma3_27b | language | 0.02896 | 0.02502 | 0.001172 | 1.1572 | 0.0009 | 0.00107 |
| gemma4_12b | language | 0.0288 | 0.02502 | 0.001165 | 1.1510 | 0.0009 | 0.00107 |
| i21k_t | vision | 0.02864 | 0.02501 | 0.001152 | 1.1452 | 0.001 | 0.00115 |
| gemma4_e2b | language | 0.02864 | 0.02501 | 0.001156 | 1.1451 | 0.0013 | 0.00141 |
| clip_b | vision | 0.02872 | 0.02501 | 0.001155 | 1.1483 | 0.0013 | 0.00141 |
| gemma3_12b | language | 0.02836 | 0.02502 | 0.001169 | 1.1336 | 0.0029 | 0.00306 |
| bloom_560m | language | 0.02836 | 0.02501 | 0.001167 | 1.1338 | 0.0033 | 0.00339 |
| bloom_1b1 | language | 0.02828 | 0.02502 | 0.00117 | 1.1302 | 0.004 | 0.004 |

**a) Caption-Scene NN k=125**

| model | type | statistic | null mean | null SD | enrichment | p | q |
|---|---|---|---|---|---|---|---|
| bloom_560m | language | 0.1356 | 0.1251 | 0.001568 | 1.0841 | 0.0001 | 0.000106 |
| bloom_1b1 | language | 0.136 | 0.1251 | 0.001665 | 1.0870 | 0.0001 | 0.000106 |
| bloom_1b7 | language | 0.1355 | 0.1251 | 0.001564 | 1.0833 | 0.0001 | 0.000106 |
| bloom_3b | language | 0.1352 | 0.1251 | 0.001632 | 1.0803 | 0.0001 | 0.000106 |
| bloom_7b1 | language | 0.1362 | 0.1251 | 0.001694 | 1.0887 | 0.0001 | 0.000106 |
| gemma_2b | language | 0.137 | 0.1251 | 0.001999 | 1.0951 | 0.0001 | 0.000106 |
| gemma_7b | language | 0.1335 | 0.1251 | 0.001695 | 1.0671 | 0.0001 | 0.000106 |
| gemma2_2b | language | 0.1362 | 0.1251 | 0.001628 | 1.0882 | 0.0001 | 0.000106 |
| gemma2_9b | language | 0.1371 | 0.1251 | 0.001652 | 1.0955 | 0.0001 | 0.000106 |
| gemma3_270m | language | 0.1373 | 0.1251 | 0.001613 | 1.0972 | 0.0001 | 0.000106 |
| gemma3_1b | language | 0.1367 | 0.1251 | 0.001645 | 1.0924 | 0.0001 | 0.000106 |
| gemma3_4b | language | 0.1371 | 0.1251 | 0.00172 | 1.0957 | 0.0001 | 0.000106 |
| gemma3_12b | language | 0.1367 | 0.1251 | 0.001716 | 1.0922 | 0.0001 | 0.000106 |
| gemma3_27b | language | 0.137 | 0.1251 | 0.001742 | 1.0951 | 0.0001 | 0.000106 |
| gemma3n_e2b | language | 0.1365 | 0.1251 | 0.002248 | 1.0905 | 0.0001 | 0.000106 |
| gemma3n_e4b | language | 0.1368 | 0.1251 | 0.002226 | 1.0934 | 0.0001 | 0.000106 |
| gemma4_e2b | language | 0.1376 | 0.1251 | 0.001679 | 1.0998 | 0.0001 | 0.000106 |
| gemma4_e4b | language | 0.1368 | 0.1251 | 0.001633 | 1.0933 | 0.0001 | 0.000106 |
| gemma4_12b | language | 0.1372 | 0.1251 | 0.00163 | 1.0965 | 0.0001 | 0.000106 |
| gemma4_31b | language | 0.1383 | 0.1251 | 0.001701 | 1.1051 | 0.0001 | 0.000106 |
| openllama_3b | language | 0.1375 | 0.1251 | 0.001709 | 1.0986 | 0.0001 | 0.000106 |
| openllama_7b | language | 0.1358 | 0.1251 | 0.001721 | 1.0853 | 0.0001 | 0.000106 |
| openllama_13b | language | 0.136 | 0.1251 | 0.001719 | 1.0872 | 0.0001 | 0.000106 |
| clip_b | vision | 0.1338 | 0.1251 | 0.001311 | 1.0690 | 0.0001 | 0.000106 |
| clip_l | vision | 0.1334 | 0.1251 | 0.001384 | 1.0663 | 0.0001 | 0.000106 |
| clip_h | vision | 0.1336 | 0.1251 | 0.001326 | 1.0676 | 0.0001 | 0.000106 |
| clip_i21k_ft_b | vision | 0.1335 | 0.1251 | 0.001233 | 1.0665 | 0.0001 | 0.000106 |
| clip_i21k_ft_l | vision | 0.132 | 0.1251 | 0.001285 | 1.0553 | 0.0001 | 0.000106 |
| clip_i21k_ft_h | vision | 0.1315 | 0.1251 | 0.001303 | 1.0507 | 0.0001 | 0.000106 |
| dinov2_s | vision | 0.1335 | 0.1251 | 0.001218 | 1.0670 | 0.0001 | 0.000106 |
| dinov2_m | vision | 0.1324 | 0.1251 | 0.001227 | 1.0580 | 0.0001 | 0.000106 |
| dinov2_l | vision | 0.1315 | 0.1251 | 0.001253 | 1.0507 | 0.0001 | 0.000106 |
| dinov2_g | vision | 0.1325 | 0.1251 | 0.001248 | 1.0592 | 0.0001 | 0.000106 |
| i21k_s | vision | 0.131 | 0.1251 | 0.001362 | 1.0470 | 0.0001 | 0.000106 |
| i21k_b | vision | 0.1312 | 0.1251 | 0.001361 | 1.0483 | 0.0001 | 0.000106 |
| i21k_l | vision | 0.1326 | 0.1251 | 0.00142 | 1.0597 | 0.0001 | 0.000106 |
| i21k_t | vision | 0.1299 | 0.1251 | 0.001237 | 1.0379 | 0.0002 | 0.000205 |
| gemma2_27b | language | 0.1303 | 0.1251 | 0.001515 | 1.0416 | 0.0003 | 0.0003 |

**b) NSD NN k=5**

| model | type | statistic | null mean | null SD | enrichment | p | q |
|---|---|---|---|---|---|---|---|
| dinov2_g | vision | 0.0064 | 0.004983 | 0.001106 | 1.2843 | 0.118 | 0.928 |
| clip_b | vision | 0.006 | 0.005007 | 0.001096 | 1.1984 | 0.209 | 0.928 |
| dinov2_l | vision | 0.0054 | 0.004984 | 0.001104 | 1.0835 | 0.37 | 0.928 |
| clip_i21k_ft_b | vision | 0.0054 | 0.004985 | 0.001083 | 1.0833 | 0.371 | 0.928 |
| i21k_b | vision | 0.0052 | 0.005006 | 0.001096 | 1.0387 | 0.453 | 0.928 |
| dinov2_s | vision | 0.005 | 0.004988 | 0.001102 | 1.0023 | 0.52 | 0.928 |
| i21k_s | vision | 0.0048 | 0.00499 | 0.001096 | 0.9619 | 0.586 | 0.928 |
| dinov2_m | vision | 0.0046 | 0.004997 | 0.001092 | 0.9206 | 0.667 | 0.928 |
| clip_l | vision | 0.0046 | 0.005005 | 0.001089 | 0.9190 | 0.669 | 0.928 |
| i21k_t | vision | 0.0044 | 0.004989 | 0.001089 | 0.8820 | 0.729 | 0.928 |
| clip_i21k_ft_l | vision | 0.0044 | 0.004991 | 0.001093 | 0.8816 | 0.729 | 0.928 |
| i21k_l | vision | 0.0038 | 0.00498 | 0.001086 | 0.7630 | 0.882 | 0.945 |
| clip_h | vision | 0.0038 | 0.004995 | 0.001101 | 0.7607 | 0.885 | 0.945 |
| clip_i21k_ft_h | vision | 0.0034 | 0.00499 | 0.001091 | 0.6813 | 0.945 | 0.945 |

**b) NSD NN k=25**

| model | type | statistic | null mean | null SD | enrichment | p | q |
|---|---|---|---|---|---|---|---|
| dinov2_s | vision | 0.02668 | 0.02501 | 0.001152 | 1.0669 | 0.0793 | 0.534 |
| i21k_s | vision | 0.02648 | 0.02503 | 0.001152 | 1.0578 | 0.11 | 0.534 |
| dinov2_l | vision | 0.02644 | 0.02502 | 0.001148 | 1.0568 | 0.114 | 0.534 |
| dinov2_g | vision | 0.02568 | 0.02502 | 0.001142 | 1.0265 | 0.285 | 0.722 |
| clip_b | vision | 0.0256 | 0.02502 | 0.001144 | 1.0233 | 0.308 | 0.722 |
| dinov2_m | vision | 0.0256 | 0.02502 | 0.001146 | 1.0233 | 0.31 | 0.722 |
| clip_l | vision | 0.02528 | 0.02502 | 0.001152 | 1.0103 | 0.413 | 0.735 |
| i21k_t | vision | 0.02524 | 0.02502 | 0.001152 | 1.0089 | 0.425 | 0.735 |
| clip_h | vision | 0.02504 | 0.02502 | 0.001148 | 1.0009 | 0.495 | 0.735 |
| i21k_l | vision | 0.0248 | 0.02502 | 0.001167 | 0.9910 | 0.575 | 0.735 |
| clip_i21k_ft_b | vision | 0.0248 | 0.02502 | 0.001163 | 0.9912 | 0.577 | 0.735 |
| i21k_b | vision | 0.02456 | 0.02503 | 0.001161 | 0.9813 | 0.658 | 0.768 |
| clip_i21k_ft_l | vision | 0.02408 | 0.02502 | 0.00116 | 0.9623 | 0.797 | 0.847 |
| clip_i21k_ft_h | vision | 0.02388 | 0.02502 | 0.001155 | 0.9544 | 0.847 | 0.847 |

**b) NSD NN k=125**

| model | type | statistic | null mean | null SD | enrichment | p | q |
|---|---|---|---|---|---|---|---|
| i21k_t | vision | 0.1263 | 0.1251 | 0.001223 | 1.0097 | 0.166 | 0.758 |
| i21k_l | vision | 0.1258 | 0.1251 | 0.001323 | 1.0059 | 0.288 | 0.758 |
| i21k_b | vision | 0.1257 | 0.1251 | 0.001272 | 1.0051 | 0.31 | 0.758 |
| clip_b | vision | 0.1256 | 0.1251 | 0.001284 | 1.0038 | 0.35 | 0.758 |
| clip_l | vision | 0.1256 | 0.1251 | 0.001332 | 1.0035 | 0.371 | 0.758 |
| dinov2_s | vision | 0.1255 | 0.1251 | 0.001223 | 1.0027 | 0.392 | 0.758 |
| dinov2_g | vision | 0.1254 | 0.1251 | 0.001237 | 1.0021 | 0.417 | 0.758 |
| clip_h | vision | 0.1253 | 0.1251 | 0.001301 | 1.0017 | 0.433 | 0.758 |
| i21k_s | vision | 0.1251 | 0.1251 | 0.001263 | 1.0002 | 0.489 | 0.758 |
| clip_i21k_ft_h | vision | 0.1249 | 0.1251 | 0.001221 | 0.9981 | 0.575 | 0.758 |
| clip_i21k_ft_l | vision | 0.1246 | 0.1251 | 0.001211 | 0.9960 | 0.656 | 0.758 |
| dinov2_l | vision | 0.1246 | 0.1251 | 0.001228 | 0.9954 | 0.685 | 0.758 |
| clip_i21k_ft_b | vision | 0.1245 | 0.1251 | 0.001204 | 0.9948 | 0.704 | 0.758 |
| dinov2_m | vision | 0.124 | 0.1251 | 0.001211 | 0.9911 | 0.823 | 0.823 |

**c) Narratives NN k=5, 18 tasks**

| model | type | statistic | null mean | null SD | enrichment | p | q |
|---|---|---|---|---|---|---|---|
| openllama_3b | language | 0.5111 | 0.2936 | 0.0515 | 1.7409 | 0.0003 | 0.0024 |
| bloom_560m | language | 0.4889 | 0.2933 | 0.04933 | 1.6670 | 0.0005 | 0.0024 |
| bloom_3b | language | 0.5 | 0.2932 | 0.05016 | 1.7056 | 0.0005 | 0.0024 |
| gemma3_270m | language | 0.4778 | 0.2934 | 0.04955 | 1.6285 | 0.0005 | 0.0024 |
| gemma3_27b | language | 0.5 | 0.2934 | 0.05353 | 1.7043 | 0.0005 | 0.0024 |
| bloom_1b7 | language | 0.4778 | 0.293 | 0.05024 | 1.6304 | 0.0008 | 0.00274 |
| gemma3_12b | language | 0.4778 | 0.2936 | 0.05113 | 1.6271 | 0.0008 | 0.00274 |
| openllama_7b | language | 0.4778 | 0.2936 | 0.05215 | 1.6274 | 0.001 | 0.00288 |
| bloom_1b1 | language | 0.4667 | 0.2939 | 0.04904 | 1.5877 | 0.0011 | 0.00288 |
| gemma4_12b | language | 0.4778 | 0.2931 | 0.05241 | 1.6303 | 0.0012 | 0.00288 |
| openllama_13b | language | 0.4667 | 0.2934 | 0.05174 | 1.5908 | 0.0015 | 0.00327 |
| gemma4_31b | language | 0.4667 | 0.2933 | 0.05437 | 1.5909 | 0.0023 | 0.0046 |
| gemma3_1b | language | 0.4556 | 0.2936 | 0.05142 | 1.5517 | 0.0027 | 0.0048 |
| bloom_7b1 | language | 0.4556 | 0.2933 | 0.0516 | 1.5534 | 0.0028 | 0.0048 |
| gemma2_9b | language | 0.4556 | 0.2936 | 0.05122 | 1.5517 | 0.0031 | 0.00496 |
| gemma3_4b | language | 0.4444 | 0.2938 | 0.05234 | 1.5129 | 0.0058 | 0.00833 |
| gemma2_2b | language | 0.4444 | 0.2933 | 0.05242 | 1.5151 | 0.0059 | 0.00833 |
| gemma4_e2b | language | 0.4333 | 0.2936 | 0.05027 | 1.4761 | 0.0068 | 0.00907 |
| gemma3n_e4b | language | 0.4333 | 0.2933 | 0.05261 | 1.4775 | 0.0085 | 0.0101 |
| gemma3n_e2b | language | 0.4333 | 0.2932 | 0.05157 | 1.4778 | 0.0088 | 0.0101 |
| gemma4_e4b | language | 0.4333 | 0.2936 | 0.05305 | 1.4757 | 0.0088 | 0.0101 |
| gemma_7b | language | 0.4222 | 0.2935 | 0.04807 | 1.4385 | 0.0093 | 0.0101 |
| gemma2_27b | language | 0.4 | 0.2941 | 0.05289 | 1.3601 | 0.0345 | 0.036 |
| gemma_2b | language | 0.3889 | 0.2938 | 0.05569 | 1.3235 | 0.0602 | 0.0602 |

**d) Narratives NN k=5, 16 tasks (no Shapes)**

| model | type | statistic | null mean | null SD | enrichment | p | q |
|---|---|---|---|---|---|---|---|
| openllama_3b | language | 0.5 | 0.3333 | 0.05312 | 1.5001 | 0.0034 | 0.0257 |
| bloom_3b | language | 0.5 | 0.3342 | 0.05367 | 1.4960 | 0.0052 | 0.0257 |
| bloom_560m | language | 0.4875 | 0.3336 | 0.05246 | 1.4615 | 0.0053 | 0.0257 |
| gemma3_27b | language | 0.4875 | 0.3339 | 0.05659 | 1.4602 | 0.0089 | 0.0257 |
| gemma3_270m | language | 0.475 | 0.3341 | 0.05217 | 1.4219 | 0.0098 | 0.0257 |
| gemma3_12b | language | 0.475 | 0.3332 | 0.05413 | 1.4257 | 0.01 | 0.0257 |
| gemma4_12b | language | 0.475 | 0.3336 | 0.05528 | 1.4237 | 0.01 | 0.0257 |
| openllama_13b | language | 0.475 | 0.3334 | 0.05482 | 1.4248 | 0.0105 | 0.0257 |
| bloom_1b7 | language | 0.475 | 0.3342 | 0.05358 | 1.4215 | 0.0107 | 0.0257 |
| openllama_7b | language | 0.475 | 0.3332 | 0.05389 | 1.4257 | 0.0107 | 0.0257 |
| bloom_1b1 | language | 0.4625 | 0.3334 | 0.05213 | 1.3870 | 0.0145 | 0.0316 |
| gemma4_31b | language | 0.4625 | 0.3335 | 0.05708 | 1.3870 | 0.0201 | 0.0402 |
| bloom_7b1 | language | 0.45 | 0.3335 | 0.05406 | 1.3491 | 0.0254 | 0.0447 |
| gemma2_9b | language | 0.45 | 0.3332 | 0.05469 | 1.3506 | 0.0261 | 0.0447 |
| gemma3_1b | language | 0.4375 | 0.3331 | 0.05383 | 1.3135 | 0.038 | 0.0603 |
| gemma2_2b | language | 0.4375 | 0.3333 | 0.05439 | 1.3126 | 0.0404 | 0.0603 |
| gemma3_4b | language | 0.4375 | 0.3331 | 0.05567 | 1.3135 | 0.0427 | 0.0603 |
| gemma4_e2b | language | 0.425 | 0.3336 | 0.05368 | 1.2741 | 0.0585 | 0.0743 |
| gemma_7b | language | 0.425 | 0.3338 | 0.05287 | 1.2731 | 0.0588 | 0.0743 |
| gemma4_e4b | language | 0.425 | 0.3337 | 0.05667 | 1.2738 | 0.069 | 0.0763 |
| gemma3n_e2b | language | 0.425 | 0.334 | 0.0569 | 1.2725 | 0.0705 | 0.0763 |
| gemma2_27b | language | 0.425 | 0.3331 | 0.05733 | 1.2757 | 0.0711 | 0.0763 |
| gemma3n_e4b | language | 0.425 | 0.334 | 0.05715 | 1.2725 | 0.0731 | 0.0763 |
| gemma_2b | language | 0.4 | 0.3332 | 0.05657 | 1.2005 | 0.139 | 0.139 |

**e) Nature Stories NN k=3**

| model | type | statistic | null mean | null SD | enrichment | p | q |
|---|---|---|---|---|---|---|---|
| gemma3_270m | language | 0.6364 | 0.2992 | 0.0847 | 2.1270 | 0.0002 | 0.0048 |
| bloom_7b1 | language | 0.5758 | 0.2996 | 0.08298 | 1.9219 | 0.0016 | 0.0192 |
| bloom_1b1 | language | 0.5455 | 0.2985 | 0.08458 | 1.8275 | 0.0032 | 0.0256 |
| gemma3_4b | language | 0.5152 | 0.2991 | 0.08587 | 1.7224 | 0.0098 | 0.0588 |
| gemma3_1b | language | 0.4848 | 0.2992 | 0.08213 | 1.6206 | 0.0225 | 0.0723 |
| gemma4_e2b | language | 0.4848 | 0.2994 | 0.08448 | 1.6196 | 0.0237 | 0.0723 |
| openllama_7b | language | 0.4848 | 0.2993 | 0.08419 | 1.6197 | 0.024 | 0.0723 |
| gemma4_e4b | language | 0.4848 | 0.2987 | 0.08452 | 1.6231 | 0.0241 | 0.0723 |
| gemma4_31b | language | 0.4848 | 0.2988 | 0.08725 | 1.6227 | 0.0283 | 0.0755 |
| bloom_1b7 | language | 0.4545 | 0.2996 | 0.08088 | 1.5173 | 0.0468 | 0.0756 |
| bloom_560m | language | 0.4545 | 0.2991 | 0.0837 | 1.5198 | 0.0485 | 0.0756 |
| gemma_7b | language | 0.4545 | 0.3001 | 0.08336 | 1.5146 | 0.0491 | 0.0756 |
| gemma3n_e2b | language | 0.4545 | 0.3001 | 0.0826 | 1.5148 | 0.0509 | 0.0756 |
| openllama_3b | language | 0.4545 | 0.2988 | 0.08339 | 1.5212 | 0.0513 | 0.0756 |
| openllama_13b | language | 0.4545 | 0.2989 | 0.08447 | 1.5207 | 0.052 | 0.0756 |
| gemma2_9b | language | 0.4545 | 0.2989 | 0.08697 | 1.5208 | 0.0555 | 0.0756 |
| gemma3_27b | language | 0.4545 | 0.2985 | 0.08711 | 1.5225 | 0.0562 | 0.0756 |
| gemma3n_e4b | language | 0.4545 | 0.3003 | 0.0849 | 1.5137 | 0.0567 | 0.0756 |
| gemma3_12b | language | 0.4545 | 0.2985 | 0.08836 | 1.5229 | 0.0604 | 0.0763 |
| gemma2_2b | language | 0.4242 | 0.299 | 0.08292 | 1.4188 | 0.0945 | 0.108 |
| bloom_3b | language | 0.4242 | 0.2996 | 0.08301 | 1.4161 | 0.0964 | 0.108 |
| gemma_2b | language | 0.4242 | 0.3001 | 0.08328 | 1.4138 | 0.0986 | 0.108 |
| gemma4_12b | language | 0.4242 | 0.2987 | 0.08594 | 1.4204 | 0.105 | 0.11 |
| gemma2_27b | language | 0.2727 | 0.2984 | 0.08243 | 0.9139 | 0.679 | 0.679 |

**f) Caption-Scene RSA**

| model | type | statistic | null mean | null SD | p | q |
|---|---|---|---|---|---|---|
| dinov2_s | vision | 0.01514 | 3.553e-05 | 0.004213 | 0.0003 | 0.0114 |
| dinov2_l | vision | 0.01396 | 3.209e-05 | 0.004243 | 0.0008 | 0.0152 |
| bloom_1b7 | language | 0.02753 | 4.089e-05 | 0.01108 | 0.0075 | 0.095 |
| dinov2_m | vision | 0.009243 | 3.601e-05 | 0.003962 | 0.011 | 0.0996 |
| dinov2_g | vision | 0.009324 | 1.987e-05 | 0.004113 | 0.0131 | 0.0996 |
| bloom_7b1 | language | 0.02452 | -3.664e-06 | 0.01216 | 0.0247 | 0.137 |
| bloom_3b | language | 0.02315 | 5.941e-05 | 0.0116 | 0.0252 | 0.137 |
| gemma_2b | language | 0.0255 | 3.685e-05 | 0.0138 | 0.036 | 0.171 |
| openllama_13b | language | 0.02098 | 5.335e-05 | 0.01204 | 0.0438 | 0.185 |
| openllama_7b | language | 0.02016 | 3.882e-05 | 0.0122 | 0.051 | 0.189 |
| gemma4_31b | language | 0.01939 | 0.000103 | 0.01219 | 0.0594 | 0.189 |
| bloom_1b1 | language | 0.01881 | 1.408e-05 | 0.01194 | 0.0596 | 0.189 |
| openllama_3b | language | 0.01808 | 3.995e-05 | 0.01227 | 0.0739 | 0.2 |
| gemma2_9b | language | 0.01555 | 0.0001227 | 0.01097 | 0.0812 | 0.2 |
| gemma3n_e2b | language | 0.01975 | 0.0002795 | 0.01395 | 0.0835 | 0.2 |
| bloom_560m | language | 0.01627 | -1.999e-05 | 0.01151 | 0.0841 | 0.2 |
| gemma4_e4b | language | 0.01473 | 4.861e-05 | 0.01167 | 0.105 | 0.233 |
| clip_i21k_ft_h | vision | 0.006383 | 4.944e-06 | 0.005471 | 0.119 | 0.233 |
| gemma3_270m | language | 0.01406 | 4.035e-05 | 0.01199 | 0.124 | 0.233 |
| gemma3n_e4b | language | 0.01657 | 0.0002468 | 0.01406 | 0.127 | 0.233 |
| clip_i21k_ft_b | vision | 0.005368 | 8.178e-06 | 0.004956 | 0.137 | 0.233 |
| gemma4_12b | language | 0.01291 | 3.71e-05 | 0.01185 | 0.139 | 0.233 |
| gemma2_2b | language | 0.01215 | 0.0001134 | 0.01103 | 0.141 | 0.233 |
| gemma4_e2b | language | 0.01225 | 3.418e-05 | 0.01207 | 0.159 | 0.25 |
| gemma3_27b | language | 0.01169 | 7.175e-05 | 0.01181 | 0.164 | 0.25 |
| clip_b | vision | 0.00685 | 1.492e-05 | 0.007308 | 0.173 | 0.252 |
| gemma3_12b | language | 0.01078 | 6.654e-05 | 0.01162 | 0.179 | 0.252 |
| gemma3_4b | language | 0.01024 | 5.438e-05 | 0.01161 | 0.191 | 0.259 |
| gemma3_1b | language | 0.007022 | 5.248e-05 | 0.01185 | 0.278 | 0.364 |
| clip_i21k_ft_l | vision | 0.00188 | 1.684e-05 | 0.005683 | 0.372 | 0.472 |
| clip_h | vision | 0.0009836 | 6.995e-05 | 0.008258 | 0.452 | 0.526 |
| i21k_l | vision | 0.0005851 | 4.776e-06 | 0.007854 | 0.47 | 0.526 |
| i21k_b | vision | 0.0004308 | -3.961e-05 | 0.007131 | 0.471 | 0.526 |
| gemma2_27b | language | 0.0003835 | -7.446e-05 | 0.008938 | 0.479 | 0.526 |
| gemma_7b | language | 0.0004421 | 0.0001204 | 0.01126 | 0.484 | 0.526 |
| clip_l | vision | -0.0002619 | 3.072e-05 | 0.008753 | 0.509 | 0.538 |
| i21k_t | vision | -0.001601 | -7.021e-05 | 0.005976 | 0.595 | 0.611 |
| i21k_s | vision | -0.0122 | -1.795e-05 | 0.007357 | 0.954 | 0.954 |

**f) NSD RSA**

| model | type | statistic | null mean | null SD | p | q |
|---|---|---|---|---|---|---|
| dinov2_l | vision | 0.007159 | -7.816e-06 | 0.003027 | 0.0114 | 0.121 |
| clip_i21k_ft_h | vision | 0.006323 | -3.918e-05 | 0.002945 | 0.0173 | 0.121 |
| i21k_t | vision | 0.007394 | -2.818e-05 | 0.003822 | 0.0301 | 0.135 |
| clip_i21k_ft_b | vision | 0.004712 | -4.59e-05 | 0.002601 | 0.0385 | 0.135 |
| dinov2_m | vision | 0.004603 | 5.709e-06 | 0.002804 | 0.0517 | 0.145 |
| i21k_s | vision | 0.005586 | -8.142e-05 | 0.004234 | 0.0905 | 0.189 |
| dinov2_g | vision | 0.004206 | 1.101e-05 | 0.003133 | 0.0947 | 0.189 |
| clip_b | vision | 0.004568 | -7.668e-05 | 0.004372 | 0.145 | 0.253 |
| clip_i21k_ft_l | vision | 0.001791 | -5.683e-05 | 0.002759 | 0.245 | 0.381 |
| dinov2_s | vision | 0.001067 | -4.485e-05 | 0.00322 | 0.362 | 0.506 |
| i21k_b | vision | 0.0008109 | -8.787e-05 | 0.00445 | 0.418 | 0.532 |
| i21k_l | vision | 7.236e-05 | -6.841e-05 | 0.004546 | 0.478 | 0.558 |
| clip_l | vision | -0.0009625 | -1.092e-05 | 0.005497 | 0.567 | 0.611 |
| clip_h | vision | -0.00418 | -5.445e-05 | 0.005194 | 0.786 | 0.786 |

**f) Narratives RSA, 18 tasks**

| model | type | statistic | null mean | null SD | p | q |
|---|---|---|---|---|---|---|
| gemma3_4b | language | 0.5814 | 0.001179 | 0.1405 | 0.0001 | 0.000686 |
| gemma3_12b | language | 0.6112 | 0.001187 | 0.1456 | 0.0001 | 0.000686 |
| gemma3_270m | language | 0.5742 | 0.001409 | 0.151 | 0.0002 | 0.000686 |
| gemma3_1b | language | 0.5653 | 0.001147 | 0.147 | 0.0002 | 0.000686 |
| gemma3_27b | language | 0.6047 | 0.001431 | 0.1511 | 0.0002 | 0.000686 |
| gemma4_e4b | language | 0.5876 | 0.001524 | 0.1508 | 0.0002 | 0.000686 |
| gemma4_12b | language | 0.6176 | 0.001225 | 0.1542 | 0.0002 | 0.000686 |
| gemma4_e2b | language | 0.5538 | 0.001587 | 0.1497 | 0.0005 | 0.00133 |
| openllama_7b | language | 0.5628 | 0.001765 | 0.1496 | 0.0005 | 0.00133 |
| openllama_3b | language | 0.5516 | 0.002018 | 0.1491 | 0.0007 | 0.00153 |
| openllama_13b | language | 0.5402 | 0.002023 | 0.1461 | 0.0007 | 0.00153 |
| gemma2_2b | language | 0.5273 | 0.00145 | 0.1546 | 0.0009 | 0.00171 |
| gemma_7b | language | 0.498 | 0.001339 | 0.1475 | 0.001 | 0.00171 |
| gemma2_9b | language | 0.5132 | 0.001359 | 0.1458 | 0.001 | 0.00171 |
| bloom_7b1 | language | 0.5486 | 0.001473 | 0.1489 | 0.0012 | 0.00192 |
| gemma3n_e2b | language | 0.5519 | 0.001556 | 0.1584 | 0.0015 | 0.00215 |
| gemma3n_e4b | language | 0.5471 | 0.001544 | 0.1594 | 0.0016 | 0.00215 |
| bloom_1b1 | language | 0.5411 | 0.001321 | 0.1577 | 0.0017 | 0.00215 |
| gemma4_31b | language | 0.5502 | 0.001788 | 0.1608 | 0.0017 | 0.00215 |
| bloom_560m | language | 0.5394 | 0.001968 | 0.164 | 0.0021 | 0.00252 |
| bloom_3b | language | 0.5207 | 0.001698 | 0.1552 | 0.0027 | 0.00309 |
| bloom_1b7 | language | 0.5189 | 0.00173 | 0.16 | 0.003 | 0.00327 |
| gemma_2b | language | 0.4399 | 0.002098 | 0.1633 | 0.0062 | 0.00647 |
| gemma2_27b | language | 0.317 | 0.00198 | 0.1599 | 0.036 | 0.036 |

**f) Narratives RSA, 16 tasks (no Shapes)**

| model | type | statistic | null mean | null SD | p | q |
|---|---|---|---|---|---|---|
| gemma3_12b | language | 0.2828 | 0.000288 | 0.1263 | 0.0123 | 0.11 |
| gemma3_270m | language | 0.2322 | 0.0006724 | 0.1062 | 0.0135 | 0.11 |
| gemma3_4b | language | 0.258 | -0.0001558 | 0.1189 | 0.0153 | 0.11 |
| gemma4_12b | language | 0.2698 | 0.0006076 | 0.1349 | 0.0184 | 0.11 |
| gemma3_27b | language | 0.2563 | 0.0001909 | 0.1347 | 0.0296 | 0.115 |
| gemma4_e4b | language | 0.2476 | 0.0008473 | 0.1348 | 0.0325 | 0.115 |
| gemma3_1b | language | 0.2201 | -0.0007226 | 0.1228 | 0.0335 | 0.115 |
| gemma4_e2b | language | 0.1531 | -0.0001501 | 0.1203 | 0.0936 | 0.199 |
| openllama_3b | language | 0.1482 | -0.001366 | 0.1175 | 0.0993 | 0.199 |
| openllama_7b | language | 0.1496 | -0.001647 | 0.1209 | 0.1 | 0.199 |
| gemma2_2b | language | 0.155 | 0.0002104 | 0.1261 | 0.113 | 0.199 |
| openllama_13b | language | 0.1584 | -0.0009213 | 0.1294 | 0.115 | 0.199 |
| gemma_7b | language | 0.1596 | 0.002049 | 0.127 | 0.116 | 0.199 |
| bloom_7b1 | language | 0.1546 | 5.018e-05 | 0.1256 | 0.117 | 0.199 |
| gemma3n_e2b | language | 0.1759 | 0.001476 | 0.1466 | 0.128 | 0.199 |
| gemma4_31b | language | 0.1543 | -0.001262 | 0.141 | 0.134 | 0.199 |
| gemma3n_e4b | language | 0.1645 | 0.001384 | 0.1471 | 0.141 | 0.199 |
| gemma2_9b | language | 0.1245 | -0.0006418 | 0.1248 | 0.16 | 0.214 |
| bloom_1b1 | language | 0.1116 | -0.000768 | 0.1321 | 0.202 | 0.256 |
| bloom_3b | language | 0.09038 | -0.0008114 | 0.1228 | 0.224 | 0.269 |
| bloom_560m | language | 0.09559 | -0.00111 | 0.1378 | 0.244 | 0.279 |
| gemma_2b | language | 0.09048 | -0.000235 | 0.1488 | 0.266 | 0.29 |
| bloom_1b7 | language | 0.06664 | -0.0009397 | 0.1357 | 0.303 | 0.316 |
| gemma2_27b | language | -0.03291 | 0.001289 | 0.16 | 0.543 | 0.543 |

**f) Nature Stories RSA**

| model | type | statistic | null mean | null SD | p | q |
|---|---|---|---|---|---|---|
| bloom_1b1 | language | 0.4991 | -0.001957 | 0.1612 | 0.0005 | 0.012 |
| gemma3_270m | language | 0.3918 | -0.001293 | 0.1714 | 0.0098 | 0.118 |
| bloom_1b7 | language | 0.333 | -0.002158 | 0.1641 | 0.0193 | 0.12 |
| gemma3_1b | language | 0.3233 | -0.002522 | 0.1693 | 0.0261 | 0.12 |
| bloom_560m | language | 0.3102 | -0.001376 | 0.1621 | 0.0268 | 0.12 |
| bloom_7b1 | language | 0.3068 | -0.002156 | 0.164 | 0.0299 | 0.12 |
| bloom_3b | language | 0.3102 | -0.001604 | 0.1694 | 0.035 | 0.12 |
| gemma3_4b | language | 0.2579 | -0.002461 | 0.1901 | 0.0882 | 0.244 |
| openllama_13b | language | 0.2551 | -0.002864 | 0.1915 | 0.0916 | 0.244 |
| openllama_3b | language | 0.2058 | -0.002753 | 0.1803 | 0.126 | 0.275 |
| gemma2_9b | language | 0.2074 | -0.003466 | 0.1931 | 0.144 | 0.275 |
| gemma3_27b | language | 0.1996 | -0.003282 | 0.1924 | 0.155 | 0.275 |
| openllama_7b | language | 0.1941 | -0.002941 | 0.191 | 0.16 | 0.275 |
| gemma3_12b | language | 0.192 | -0.003324 | 0.2004 | 0.169 | 0.275 |
| gemma4_31b | language | 0.184 | -0.003724 | 0.191 | 0.172 | 0.275 |
| gemma4_e2b | language | 0.1622 | -0.002604 | 0.1882 | 0.195 | 0.287 |
| gemma4_12b | language | 0.1698 | -0.002515 | 0.1996 | 0.206 | 0.287 |
| gemma4_e4b | language | 0.1504 | -0.003025 | 0.1878 | 0.215 | 0.287 |
| gemma2_2b | language | 0.1291 | -0.0025 | 0.1855 | 0.245 | 0.309 |
| gemma3n_e4b | language | 0.04711 | -0.002189 | 0.169 | 0.388 | 0.443 |
| gemma_7b | language | 0.05188 | -0.0002249 | 0.1834 | 0.393 | 0.443 |
| gemma3n_e2b | language | 0.03954 | -0.002037 | 0.1736 | 0.406 | 0.443 |
| gemma_2b | language | -0.01198 | -0.0003413 | 0.184 | 0.53 | 0.553 |
| gemma2_27b | language | -0.1615 | -0.002446 | 0.1563 | 0.839 | 0.839 |

**g) Narratives NN k=5, depth 0.25**

| model | type | statistic | null mean | null SD | enrichment | p | q |
|---|---|---|---|---|---|---|---|
| gemma_7b | language | 0.5222 | 0.2929 | 0.04912 | 1.7832 | 0.0002 | 0.001 |
| gemma2_2b | language | 0.5222 | 0.2928 | 0.04804 | 1.7835 | 0.0003 | 0.001 |
| gemma2_9b | language | 0.5111 | 0.2929 | 0.04928 | 1.7451 | 0.0003 | 0.001 |
| gemma2_27b | language | 0.5111 | 0.2927 | 0.05078 | 1.7460 | 0.0003 | 0.001 |
| gemma3n_e4b | language | 0.5111 | 0.2931 | 0.05067 | 1.7438 | 0.0003 | 0.001 |
| openllama_13b | language | 0.5222 | 0.293 | 0.0487 | 1.7821 | 0.0003 | 0.001 |
| gemma_2b | language | 0.5111 | 0.2928 | 0.04903 | 1.7459 | 0.0004 | 0.001 |
| gemma3_27b | language | 0.5111 | 0.2929 | 0.04858 | 1.7450 | 0.0004 | 0.001 |
| openllama_7b | language | 0.5 | 0.2934 | 0.04912 | 1.7042 | 0.0004 | 0.001 |
| bloom_7b1 | language | 0.5 | 0.2929 | 0.0493 | 1.7070 | 0.0005 | 0.001 |
| gemma3_12b | language | 0.5111 | 0.2929 | 0.04964 | 1.7451 | 0.0005 | 0.001 |
| openllama_3b | language | 0.5111 | 0.293 | 0.04815 | 1.7445 | 0.0005 | 0.001 |
| bloom_560m | language | 0.5 | 0.2932 | 0.05043 | 1.7056 | 0.0007 | 0.0012 |
| gemma3_1b | language | 0.5 | 0.2928 | 0.04839 | 1.7079 | 0.0007 | 0.0012 |
| gemma3n_e2b | language | 0.4778 | 0.2932 | 0.05053 | 1.6295 | 0.0008 | 0.0012 |
| gemma4_e4b | language | 0.4778 | 0.2932 | 0.0518 | 1.6295 | 0.0008 | 0.0012 |
| gemma3_4b | language | 0.4889 | 0.2926 | 0.04909 | 1.6711 | 0.0009 | 0.00127 |
| gemma4_e2b | language | 0.5 | 0.2929 | 0.04967 | 1.7073 | 0.001 | 0.00133 |
| gemma3_270m | language | 0.4889 | 0.2936 | 0.05025 | 1.6654 | 0.0013 | 0.00164 |
| gemma4_31b | language | 0.4778 | 0.2938 | 0.05497 | 1.6262 | 0.0017 | 0.00204 |
| bloom_3b | language | 0.4778 | 0.2934 | 0.05157 | 1.6284 | 0.0018 | 0.00206 |
| bloom_1b1 | language | 0.4667 | 0.2932 | 0.05108 | 1.5915 | 0.0024 | 0.00262 |
| bloom_1b7 | language | 0.4333 | 0.2936 | 0.0498 | 1.4760 | 0.007 | 0.0073 |
| gemma4_12b | language | 0.4333 | 0.2937 | 0.0506 | 1.4755 | 0.0077 | 0.0077 |

**g) Narratives NN k=5, depth 0.50**

| model | type | statistic | null mean | null SD | enrichment | p | q |
|---|---|---|---|---|---|---|---|
| gemma_2b | language | 0.5333 | 0.2927 | 0.04931 | 1.8221 | 0.0002 | 0.0008 |
| gemma2_2b | language | 0.5222 | 0.2927 | 0.04937 | 1.7844 | 0.0003 | 0.0008 |
| gemma3_1b | language | 0.5333 | 0.2927 | 0.04886 | 1.8221 | 0.0003 | 0.0008 |
| gemma3_12b | language | 0.5 | 0.2935 | 0.0498 | 1.7034 | 0.0003 | 0.0008 |
| gemma3n_e4b | language | 0.5111 | 0.2934 | 0.05136 | 1.7419 | 0.0003 | 0.0008 |
| openllama_3b | language | 0.5222 | 0.2926 | 0.04923 | 1.7850 | 0.0003 | 0.0008 |
| openllama_7b | language | 0.5111 | 0.2929 | 0.04961 | 1.7448 | 0.0003 | 0.0008 |
| gemma_7b | language | 0.5111 | 0.2927 | 0.04995 | 1.7460 | 0.0004 | 0.0008 |
| gemma3_4b | language | 0.5111 | 0.2929 | 0.04875 | 1.7448 | 0.0004 | 0.0008 |
| gemma4_e4b | language | 0.4889 | 0.2933 | 0.05154 | 1.6668 | 0.0004 | 0.0008 |
| gemma4_12b | language | 0.5111 | 0.2932 | 0.05023 | 1.7434 | 0.0004 | 0.0008 |
| openllama_13b | language | 0.5 | 0.2931 | 0.04954 | 1.7059 | 0.0004 | 0.0008 |
| bloom_7b1 | language | 0.5111 | 0.2926 | 0.04959 | 1.7468 | 0.0005 | 0.000857 |
| gemma3n_e2b | language | 0.5 | 0.293 | 0.04979 | 1.7065 | 0.0005 | 0.000857 |
| gemma2_27b | language | 0.5 | 0.2931 | 0.04931 | 1.7057 | 0.0006 | 0.0009 |
| gemma4_31b | language | 0.4889 | 0.2933 | 0.05056 | 1.6667 | 0.0006 | 0.0009 |
| bloom_1b7 | language | 0.4889 | 0.293 | 0.04871 | 1.6686 | 0.0007 | 0.000988 |
| bloom_1b1 | language | 0.4889 | 0.293 | 0.04904 | 1.6684 | 0.0009 | 0.00108 |
| gemma3_270m | language | 0.5111 | 0.2929 | 0.04911 | 1.7451 | 0.0009 | 0.00108 |
| gemma3_27b | language | 0.4889 | 0.2933 | 0.05239 | 1.6671 | 0.0009 | 0.00108 |
| bloom_560m | language | 0.4889 | 0.2932 | 0.04829 | 1.6674 | 0.001 | 0.00114 |
| bloom_3b | language | 0.4889 | 0.2932 | 0.05054 | 1.6677 | 0.0013 | 0.00136 |
| gemma2_9b | language | 0.4778 | 0.2931 | 0.05129 | 1.6300 | 0.0013 | 0.00136 |
| gemma4_e2b | language | 0.4444 | 0.2932 | 0.05064 | 1.5158 | 0.0038 | 0.0038 |

**g) Narratives NN k=5, depth 0.67**

| model | type | statistic | null mean | null SD | enrichment | p | q |
|---|---|---|---|---|---|---|---|
| gemma_2b | language | 0.5333 | 0.2928 | 0.048 | 1.8213 | 0.0002 | 0.000738 |
| gemma4_12b | language | 0.5444 | 0.2934 | 0.04993 | 1.8557 | 0.0002 | 0.000738 |
| openllama_3b | language | 0.5333 | 0.293 | 0.04862 | 1.8201 | 0.0002 | 0.000738 |
| openllama_13b | language | 0.5333 | 0.2935 | 0.05146 | 1.8173 | 0.0002 | 0.000738 |
| gemma2_9b | language | 0.5333 | 0.2934 | 0.04988 | 1.8175 | 0.0003 | 0.000738 |
| gemma3_4b | language | 0.5222 | 0.2936 | 0.0506 | 1.7786 | 0.0003 | 0.000738 |
| gemma3_12b | language | 0.5222 | 0.2935 | 0.05102 | 1.7794 | 0.0003 | 0.000738 |
| gemma4_e2b | language | 0.5111 | 0.2934 | 0.0518 | 1.7420 | 0.0003 | 0.000738 |
| openllama_7b | language | 0.5222 | 0.2932 | 0.04973 | 1.7813 | 0.0003 | 0.000738 |
| bloom_3b | language | 0.5 | 0.2928 | 0.05043 | 1.7074 | 0.0004 | 0.000738 |
| bloom_7b1 | language | 0.5 | 0.2926 | 0.04791 | 1.7089 | 0.0004 | 0.000738 |
| gemma2_2b | language | 0.5222 | 0.2931 | 0.04959 | 1.7816 | 0.0004 | 0.000738 |
| gemma3_1b | language | 0.5111 | 0.2931 | 0.04955 | 1.7437 | 0.0004 | 0.000738 |
| bloom_1b1 | language | 0.5111 | 0.2928 | 0.04929 | 1.7456 | 0.0005 | 0.00075 |
| gemma_7b | language | 0.5 | 0.2933 | 0.04982 | 1.7048 | 0.0005 | 0.00075 |
| gemma4_31b | language | 0.4889 | 0.2932 | 0.0495 | 1.6673 | 0.0005 | 0.00075 |
| gemma3_270m | language | 0.4889 | 0.2929 | 0.04759 | 1.6690 | 0.0006 | 0.0008 |
| gemma4_e4b | language | 0.4889 | 0.2935 | 0.05446 | 1.6657 | 0.0006 | 0.0008 |
| bloom_1b7 | language | 0.4778 | 0.2929 | 0.04858 | 1.6312 | 0.0008 | 0.00101 |
| bloom_560m | language | 0.4778 | 0.2929 | 0.04931 | 1.6314 | 0.001 | 0.0012 |
| gemma2_27b | language | 0.4667 | 0.2935 | 0.04953 | 1.5901 | 0.0011 | 0.00126 |
| gemma3_27b | language | 0.4667 | 0.2936 | 0.05126 | 1.5896 | 0.0014 | 0.00153 |
| gemma3n_e2b | language | 0.4444 | 0.2939 | 0.0503 | 1.5120 | 0.005 | 0.00522 |
| gemma3n_e4b | language | 0.4111 | 0.2931 | 0.04983 | 1.4024 | 0.0185 | 0.0185 |

**g) Narratives NN k=5, depth 0.75**

| model | type | statistic | null mean | null SD | enrichment | p | q |
|---|---|---|---|---|---|---|---|
| gemma_2b | language | 0.5222 | 0.2933 | 0.05001 | 1.7806 | 0.0002 | 0.00109 |
| gemma2_9b | language | 0.5222 | 0.2934 | 0.05047 | 1.7797 | 0.0002 | 0.00109 |
| gemma3_4b | language | 0.5556 | 0.2936 | 0.05254 | 1.8921 | 0.0002 | 0.00109 |
| bloom_7b1 | language | 0.5111 | 0.2928 | 0.04931 | 1.7454 | 0.0003 | 0.00109 |
| openllama_13b | language | 0.5 | 0.2934 | 0.05236 | 1.7040 | 0.0003 | 0.00109 |
| gemma2_2b | language | 0.5111 | 0.2932 | 0.04918 | 1.7435 | 0.0004 | 0.00109 |
| gemma3_12b | language | 0.5 | 0.2936 | 0.0505 | 1.7031 | 0.0004 | 0.00109 |
| openllama_3b | language | 0.5111 | 0.2933 | 0.05102 | 1.7427 | 0.0004 | 0.00109 |
| gemma3_270m | language | 0.5 | 0.2927 | 0.04887 | 1.7080 | 0.0005 | 0.00109 |
| gemma3_1b | language | 0.5111 | 0.2932 | 0.04922 | 1.7435 | 0.0005 | 0.00109 |
| gemma4_12b | language | 0.4778 | 0.2928 | 0.04885 | 1.6318 | 0.0005 | 0.00109 |
| bloom_3b | language | 0.4889 | 0.293 | 0.0491 | 1.6684 | 0.0006 | 0.00111 |
| openllama_7b | language | 0.5 | 0.2933 | 0.0514 | 1.7046 | 0.0006 | 0.00111 |
| bloom_1b1 | language | 0.4889 | 0.293 | 0.04861 | 1.6686 | 0.0007 | 0.0012 |
| gemma4_e2b | language | 0.4778 | 0.2929 | 0.04919 | 1.6313 | 0.0008 | 0.00128 |
| bloom_560m | language | 0.4778 | 0.2932 | 0.05015 | 1.6295 | 0.0009 | 0.00135 |
| gemma4_e4b | language | 0.4778 | 0.2936 | 0.05181 | 1.6272 | 0.001 | 0.00139 |
| bloom_1b7 | language | 0.4667 | 0.2932 | 0.0481 | 1.5916 | 0.0011 | 0.00139 |
| gemma_7b | language | 0.4889 | 0.2936 | 0.05183 | 1.6653 | 0.0011 | 0.00139 |
| gemma3n_e4b | language | 0.4778 | 0.2941 | 0.05541 | 1.6248 | 0.0014 | 0.00168 |
| gemma2_27b | language | 0.4667 | 0.2933 | 0.0544 | 1.5909 | 0.0016 | 0.00183 |
| gemma3_27b | language | 0.4667 | 0.294 | 0.05425 | 1.5872 | 0.002 | 0.00218 |
| gemma4_31b | language | 0.4556 | 0.2937 | 0.05206 | 1.5513 | 0.0027 | 0.00282 |
| gemma3n_e2b | language | 0.4444 | 0.2937 | 0.05091 | 1.5132 | 0.0039 | 0.0039 |

**g) Nature Stories NN k=3, depth 0.25**

| model | type | statistic | null mean | null SD | enrichment | p | q |
|---|---|---|---|---|---|---|---|
| gemma4_e4b | language | 0.6061 | 0.3003 | 0.08017 | 2.0185 | 0.0005 | 0.006 |
| gemma4_31b | language | 0.6061 | 0.2995 | 0.08248 | 2.0238 | 0.0005 | 0.006 |
| gemma2_27b | language | 0.5758 | 0.2992 | 0.0838 | 1.9243 | 0.0012 | 0.00624 |
| gemma_2b | language | 0.5758 | 0.2993 | 0.08101 | 1.9235 | 0.0013 | 0.00624 |
| gemma2_2b | language | 0.5758 | 0.2998 | 0.08213 | 1.9203 | 0.0013 | 0.00624 |
| gemma3_27b | language | 0.5758 | 0.2997 | 0.08234 | 1.9208 | 0.0018 | 0.00651 |
| openllama_7b | language | 0.5758 | 0.2993 | 0.08277 | 1.9236 | 0.0019 | 0.00651 |
| gemma3_4b | language | 0.5455 | 0.2996 | 0.08209 | 1.8208 | 0.003 | 0.00816 |
| gemma4_e2b | language | 0.5455 | 0.2995 | 0.0813 | 1.8211 | 0.0033 | 0.00816 |
| openllama_3b | language | 0.5455 | 0.2997 | 0.08244 | 1.8200 | 0.0034 | 0.00816 |
| bloom_7b1 | language | 0.5152 | 0.2991 | 0.08012 | 1.7221 | 0.0084 | 0.017 |
| gemma3_270m | language | 0.5152 | 0.2997 | 0.08262 | 1.7187 | 0.0085 | 0.017 |
| gemma3n_e2b | language | 0.5152 | 0.2997 | 0.08317 | 1.7187 | 0.0101 | 0.0177 |
| gemma_7b | language | 0.5152 | 0.2994 | 0.08287 | 1.7209 | 0.0103 | 0.0177 |
| gemma3_1b | language | 0.5152 | 0.2996 | 0.08383 | 1.7194 | 0.0114 | 0.0182 |
| gemma3n_e4b | language | 0.4848 | 0.2999 | 0.07897 | 1.6170 | 0.0181 | 0.0271 |
| gemma2_9b | language | 0.4848 | 0.3 | 0.08324 | 1.6164 | 0.0235 | 0.0332 |
| gemma3_12b | language | 0.4848 | 0.2993 | 0.08369 | 1.6201 | 0.0253 | 0.0337 |
| bloom_3b | language | 0.4545 | 0.2985 | 0.08085 | 1.5226 | 0.0461 | 0.0512 |
| bloom_560m | language | 0.4545 | 0.2988 | 0.0824 | 1.5211 | 0.0476 | 0.0512 |
| bloom_1b1 | language | 0.4545 | 0.299 | 0.08301 | 1.5200 | 0.0478 | 0.0512 |
| openllama_13b | language | 0.4545 | 0.2992 | 0.08286 | 1.5190 | 0.0483 | 0.0512 |
| bloom_1b7 | language | 0.4545 | 0.2988 | 0.08178 | 1.5212 | 0.0491 | 0.0512 |
| gemma4_12b | language | 0.4242 | 0.2991 | 0.08286 | 1.4185 | 0.0958 | 0.0958 |

**g) Nature Stories NN k=3, depth 0.50**

| model | type | statistic | null mean | null SD | enrichment | p | q |
|---|---|---|---|---|---|---|---|
| gemma3_270m | language | 0.5758 | 0.2992 | 0.08217 | 1.9244 | 0.0008 | 0.0192 |
| bloom_560m | language | 0.5455 | 0.2993 | 0.08094 | 1.8225 | 0.0022 | 0.0252 |
| gemma_2b | language | 0.5455 | 0.2998 | 0.08323 | 1.8196 | 0.0036 | 0.0252 |
| bloom_1b1 | language | 0.5455 | 0.2997 | 0.08221 | 1.8197 | 0.0042 | 0.0252 |
| gemma3_1b | language | 0.5152 | 0.2996 | 0.08061 | 1.7197 | 0.0069 | 0.0291 |
| gemma2_2b | language | 0.5152 | 0.2999 | 0.08123 | 1.7175 | 0.0079 | 0.0291 |
| bloom_3b | language | 0.5152 | 0.2998 | 0.08226 | 1.7184 | 0.0096 | 0.0291 |
| openllama_3b | language | 0.5152 | 0.2991 | 0.08268 | 1.7221 | 0.0097 | 0.0291 |
| gemma3n_e4b | language | 0.5152 | 0.2994 | 0.08353 | 1.7204 | 0.0116 | 0.0309 |
| openllama_7b | language | 0.4848 | 0.2992 | 0.082 | 1.6203 | 0.0209 | 0.0417 |
| gemma4_e2b | language | 0.4848 | 0.3002 | 0.0816 | 1.6151 | 0.0227 | 0.0417 |
| bloom_7b1 | language | 0.4848 | 0.2998 | 0.08186 | 1.6174 | 0.0238 | 0.0417 |
| bloom_1b7 | language | 0.4848 | 0.2999 | 0.08273 | 1.6167 | 0.024 | 0.0417 |
| gemma_7b | language | 0.4848 | 0.2997 | 0.08357 | 1.6176 | 0.0243 | 0.0417 |
| gemma3n_e2b | language | 0.4545 | 0.3 | 0.0807 | 1.5154 | 0.0433 | 0.0671 |
| gemma3_4b | language | 0.4545 | 0.2997 | 0.08231 | 1.5169 | 0.0471 | 0.0671 |
| openllama_13b | language | 0.4545 | 0.299 | 0.08283 | 1.5202 | 0.0493 | 0.0671 |
| gemma2_9b | language | 0.4545 | 0.2994 | 0.08331 | 1.5180 | 0.051 | 0.0671 |
| gemma4_e4b | language | 0.4545 | 0.2994 | 0.0831 | 1.5184 | 0.0531 | 0.0671 |
| gemma4_12b | language | 0.4242 | 0.2995 | 0.08193 | 1.4163 | 0.0936 | 0.111 |
| gemma4_31b | language | 0.4242 | 0.2989 | 0.08454 | 1.4193 | 0.097 | 0.111 |
| gemma3_12b | language | 0.3939 | 0.2988 | 0.08213 | 1.3185 | 0.165 | 0.171 |
| gemma2_27b | language | 0.3939 | 0.299 | 0.08291 | 1.3176 | 0.167 | 0.171 |
| gemma3_27b | language | 0.3939 | 0.2991 | 0.08344 | 1.3169 | 0.171 | 0.171 |

**g) Nature Stories NN k=3, depth 0.67**

| model | type | statistic | null mean | null SD | enrichment | p | q |
|---|---|---|---|---|---|---|---|
| gemma3_270m | language | 0.6364 | 0.2994 | 0.08245 | 2.1258 | 0.0002 | 0.0048 |
| gemma_2b | language | 0.5455 | 0.2998 | 0.08164 | 1.8191 | 0.0029 | 0.0288 |
| gemma4_e2b | language | 0.5455 | 0.2986 | 0.07963 | 1.8267 | 0.0036 | 0.0288 |
| gemma3n_e4b | language | 0.5455 | 0.3002 | 0.08315 | 1.8167 | 0.005 | 0.03 |
| gemma2_27b | language | 0.5152 | 0.2994 | 0.08299 | 1.7205 | 0.0085 | 0.0357 |
| gemma2_2b | language | 0.5152 | 0.2995 | 0.08226 | 1.7203 | 0.0092 | 0.0357 |
| gemma3_12b | language | 0.5152 | 0.2993 | 0.08266 | 1.7214 | 0.0104 | 0.0357 |
| openllama_7b | language | 0.4848 | 0.2997 | 0.08197 | 1.6177 | 0.0199 | 0.0463 |
| openllama_3b | language | 0.4848 | 0.2999 | 0.08197 | 1.6166 | 0.0226 | 0.0463 |
| gemma2_9b | language | 0.4848 | 0.2992 | 0.08277 | 1.6207 | 0.0228 | 0.0463 |
| gemma3_4b | language | 0.4848 | 0.2994 | 0.08256 | 1.6197 | 0.0228 | 0.0463 |
| gemma3_27b | language | 0.4848 | 0.299 | 0.08262 | 1.6213 | 0.0235 | 0.0463 |
| bloom_3b | language | 0.4848 | 0.2998 | 0.08296 | 1.6170 | 0.0251 | 0.0463 |
| bloom_1b1 | language | 0.4545 | 0.3002 | 0.08001 | 1.5144 | 0.0449 | 0.0578 |
| gemma4_12b | language | 0.4545 | 0.299 | 0.08041 | 1.5201 | 0.0451 | 0.0578 |
| gemma_7b | language | 0.4545 | 0.2993 | 0.08152 | 1.5185 | 0.0467 | 0.0578 |
| gemma4_e4b | language | 0.4545 | 0.2993 | 0.08068 | 1.5189 | 0.0469 | 0.0578 |
| gemma3n_e2b | language | 0.4545 | 0.2998 | 0.08372 | 1.5159 | 0.0489 | 0.0578 |
| gemma3_1b | language | 0.4545 | 0.2995 | 0.08361 | 1.5175 | 0.0494 | 0.0578 |
| openllama_13b | language | 0.4545 | 0.2996 | 0.08323 | 1.5173 | 0.0498 | 0.0578 |
| gemma4_31b | language | 0.4545 | 0.2996 | 0.08445 | 1.5172 | 0.0524 | 0.0578 |
| bloom_7b1 | language | 0.4545 | 0.3001 | 0.08352 | 1.5148 | 0.053 | 0.0578 |
| bloom_560m | language | 0.4242 | 0.2993 | 0.08216 | 1.4176 | 0.0934 | 0.0963 |
| bloom_1b7 | language | 0.4242 | 0.2997 | 0.08315 | 1.4155 | 0.0963 | 0.0963 |

**g) Nature Stories NN k=3, depth 0.75**

| model | type | statistic | null mean | null SD | enrichment | p | q |
|---|---|---|---|---|---|---|---|
| gemma2_9b | language | 0.5455 | 0.2993 | 0.08239 | 1.8224 | 0.0029 | 0.0271 |
| gemma3_4b | language | 0.5152 | 0.2997 | 0.07962 | 1.7187 | 0.0068 | 0.0271 |
| bloom_1b1 | language | 0.5152 | 0.2994 | 0.08046 | 1.7206 | 0.0082 | 0.0271 |
| gemma3_27b | language | 0.5152 | 0.2994 | 0.08207 | 1.7204 | 0.0083 | 0.0271 |
| gemma3_1b | language | 0.5152 | 0.2997 | 0.08323 | 1.7190 | 0.0088 | 0.0271 |
| bloom_7b1 | language | 0.5152 | 0.2999 | 0.08252 | 1.7175 | 0.0097 | 0.0271 |
| gemma3_270m | language | 0.5152 | 0.2999 | 0.08308 | 1.7176 | 0.0098 | 0.0271 |
| gemma2_2b | language | 0.5152 | 0.2995 | 0.08295 | 1.7203 | 0.01 | 0.0271 |
| gemma4_e2b | language | 0.5152 | 0.2993 | 0.08287 | 1.7210 | 0.0105 | 0.0271 |
| gemma3n_e2b | language | 0.5152 | 0.2992 | 0.08405 | 1.7217 | 0.0113 | 0.0271 |
| openllama_3b | language | 0.4848 | 0.2996 | 0.07964 | 1.6185 | 0.0191 | 0.0401 |
| gemma_7b | language | 0.4848 | 0.2994 | 0.08309 | 1.6193 | 0.0213 | 0.0401 |
| bloom_1b7 | language | 0.4848 | 0.2996 | 0.08339 | 1.6183 | 0.0217 | 0.0401 |
| gemma3_12b | language | 0.4848 | 0.2989 | 0.08344 | 1.6219 | 0.0237 | 0.0403 |
| gemma4_e4b | language | 0.4848 | 0.2995 | 0.08416 | 1.6188 | 0.0252 | 0.0403 |
| bloom_560m | language | 0.4545 | 0.2989 | 0.0805 | 1.5206 | 0.0433 | 0.0588 |
| gemma_2b | language | 0.4545 | 0.2996 | 0.08125 | 1.5172 | 0.0443 | 0.0588 |
| openllama_7b | language | 0.4545 | 0.2992 | 0.08395 | 1.5190 | 0.0503 | 0.0588 |
| gemma4_31b | language | 0.4545 | 0.2994 | 0.08371 | 1.5180 | 0.0514 | 0.0588 |
| gemma3n_e4b | language | 0.4545 | 0.2993 | 0.08291 | 1.5186 | 0.0519 | 0.0588 |
| gemma4_12b | language | 0.4545 | 0.2993 | 0.08409 | 1.5185 | 0.0532 | 0.0588 |
| gemma2_27b | language | 0.4545 | 0.2989 | 0.08478 | 1.5208 | 0.0539 | 0.0588 |
| openllama_13b | language | 0.4242 | 0.2992 | 0.08533 | 1.4177 | 0.103 | 0.108 |
| bloom_3b | language | 0.3636 | 0.2999 | 0.08524 | 1.2127 | 0.28 | 0.28 |

## 4. Correlation between the null statistics of two models

Pearson correlation, across the 10,000 relabellings, between the null statistics of each pair of
models of the family (for NN the total of common neighbours of the relabelling; for RSA the
coefficient). Median, minimum and maximum over the pairs. Requested: families a (k = 25), c, d, e
and the RSA of Caption-Scene and Narratives; all families are listed. For Caption-Scene the pairs
are split into language-language, language-vision and vision-vision, and "all" is the 703 pairs of
the 38-model BH family.

| family | pairs of models | number of pairs | median r | min r | max r |
|---|---|---|---|---|---|
| a) Caption-Scene NN k=5 | language-language | 276 | 0.651 | 0.309 | 0.843 |
| a) Caption-Scene NN k=5 | language-vision | 336 | 0.183 | 0.086 | 0.221 |
| a) Caption-Scene NN k=5 | vision-vision | 91 | 0.487 | 0.365 | 0.768 |
| a) Caption-Scene NN k=5 | all | 703 | 0.336 | 0.086 | 0.843 |
| a) Caption-Scene NN k=25 | language-language | 276 | 0.702 | 0.330 | 0.883 |
| a) Caption-Scene NN k=25 | language-vision | 336 | 0.281 | 0.106 | 0.339 |
| a) Caption-Scene NN k=25 | vision-vision | 91 | 0.594 | 0.466 | 0.782 |
| a) Caption-Scene NN k=25 | all | 703 | 0.386 | 0.106 | 0.883 |
| a) Caption-Scene NN k=125 | language-language | 276 | 0.748 | 0.384 | 0.956 |
| a) Caption-Scene NN k=125 | language-vision | 336 | 0.200 | 0.037 | 0.295 |
| a) Caption-Scene NN k=125 | vision-vision | 91 | 0.386 | 0.247 | 0.762 |
| a) Caption-Scene NN k=125 | all | 703 | 0.332 | 0.037 | 0.956 |
| b) NSD NN k=5 | vision-vision | 91 | 0.500 | 0.382 | 0.769 |
| b) NSD NN k=25 | vision-vision | 91 | 0.639 | 0.546 | 0.817 |
| b) NSD NN k=125 | vision-vision | 91 | 0.487 | 0.336 | 0.818 |
| c) Narratives NN k=5, 18 tasks | language-language | 276 | 0.719 | 0.285 | 0.980 |
| d) Narratives NN k=5, 16 tasks (no Shapes) | language-language | 276 | 0.710 | 0.265 | 0.989 |
| e) Nature Stories NN k=3 | language-language | 276 | 0.624 | 0.093 | 0.940 |
| f) Caption-Scene RSA | language-language | 276 | 0.772 | 0.238 | 0.974 |
| f) Caption-Scene RSA | language-vision | 336 | 0.121 | -0.139 | 0.281 |
| f) Caption-Scene RSA | vision-vision | 91 | 0.220 | -0.149 | 0.768 |
| f) Caption-Scene RSA | all | 703 | 0.231 | -0.149 | 0.974 |
| f) NSD RSA | vision-vision | 91 | 0.229 | 0.013 | 0.803 |
| f) Narratives RSA, 18 tasks | language-language | 276 | 0.897 | 0.518 | 0.998 |
| f) Narratives RSA, 16 tasks (no Shapes) | language-language | 276 | 0.713 | 0.154 | 0.996 |
| f) Nature Stories RSA | language-language | 276 | 0.803 | 0.185 | 0.988 |
| g) Narratives NN k=5, depth 0.25 | language-language | 276 | 0.766 | 0.546 | 0.945 |
| g) Narratives NN k=5, depth 0.50 | language-language | 276 | 0.801 | 0.447 | 0.953 |
| g) Narratives NN k=5, depth 0.67 | language-language | 276 | 0.790 | 0.224 | 0.943 |
| g) Narratives NN k=5, depth 0.75 | language-language | 276 | 0.793 | 0.470 | 0.945 |
| g) Nature Stories NN k=3, depth 0.25 | language-language | 276 | 0.692 | 0.316 | 0.939 |
| g) Nature Stories NN k=3, depth 0.50 | language-language | 276 | 0.684 | 0.272 | 0.937 |
| g) Nature Stories NN k=3, depth 0.67 | language-language | 276 | 0.730 | 0.241 | 0.942 |
| g) Nature Stories NN k=3, depth 0.75 | language-language | 276 | 0.714 | 0.205 | 0.969 |
| Narratives RSA, depth 0.25 | language-language | 276 | 0.943 | 0.853 | 0.996 |
| Narratives RSA, depth 0.50 | language-language | 276 | 0.924 | 0.604 | 0.988 |
| Narratives RSA, depth 0.67 | language-language | 276 | 0.934 | 0.465 | 0.989 |
| Narratives RSA, depth 0.75 | language-language | 276 | 0.924 | 0.704 | 0.995 |
| Nature Stories RSA, depth 0.25 | language-language | 276 | 0.798 | 0.466 | 0.969 |
| Nature Stories RSA, depth 0.50 | language-language | 276 | 0.783 | 0.151 | 0.965 |
| Nature Stories RSA, depth 0.67 | language-language | 276 | 0.842 | -0.167 | 0.982 |
| Nature Stories RSA, depth 0.75 | language-language | 276 | 0.812 | 0.213 | 0.971 |

## 5. One test per family

### 5.1 Median and mean over the models

Observed: the median (or mean) over the models of the statistic of section 3. Null: the same
median (or mean) over the models within each relabelling, which is well defined because all models
share relabelling r. p = (1 + #{null >= observed})/(1 + R). With an even number of models the
median is the mean of the two middle values.

| family | statistic over models | observed | null mean | null SD | p |
|---|---|---|---|---|---|
| a) Caption-Scene NN k=5 | median | 0.0066 | 0.004982 | 0.0007421 | 0.0229 |
| a) Caption-Scene NN k=5 | mean | 0.006679 | 0.005 | 0.0006955 | 0.0117 |
| a) Caption-Scene NN k=25 | median | 0.02926 | 0.02501 | 0.0008542 | 0.0001 |
| a) Caption-Scene NN k=25 | mean | 0.02932 | 0.02502 | 0.0008129 | 0.0001 |
| a) Caption-Scene NN k=125 | median | 0.1357 | 0.1251 | 0.001184 | 0.0001 |
| a) Caption-Scene NN k=125 | mean | 0.1348 | 0.1251 | 0.001074 | 0.0001 |
| b) NSD NN k=5 | median | 0.0047 | 0.004979 | 0.0008339 | 0.637 |
| b) NSD NN k=5 | mean | 0.0048 | 0.004992 | 0.0008174 | 0.584 |
| b) NSD NN k=25 | median | 0.02526 | 0.02502 | 0.000956 | 0.398 |
| b) NSD NN k=25 | mean | 0.0253 | 0.02502 | 0.0009477 | 0.38 |
| b) NSD NN k=125 | median | 0.1254 | 0.1251 | 0.0009236 | 0.39 |
| b) NSD NN k=125 | mean | 0.1252 | 0.1251 | 0.0009071 | 0.455 |
| c) Narratives NN k=5, 18 tasks | median | 0.4611 | 0.293 | 0.0446 | 0.0007 |
| c) Narratives NN k=5, 18 tasks | mean | 0.4579 | 0.2935 | 0.04323 | 0.0006 |
| d) Narratives NN k=5, 16 tasks (no Shapes) | median | 0.4562 | 0.3332 | 0.04716 | 0.011 |
| d) Narratives NN k=5, 16 tasks (no Shapes) | mean | 0.4547 | 0.3335 | 0.04591 | 0.0092 |
| e) Nature Stories NN k=3 | median | 0.4545 | 0.2986 | 0.06905 | 0.0214 |
| e) Nature Stories NN k=3 | mean | 0.4672 | 0.2992 | 0.06696 | 0.0081 |
| f) Caption-Scene RSA | median | 0.0122 | 2.504e-05 | 0.007703 | 0.0594 |
| f) Caption-Scene RSA | mean | 0.01129 | 4.533e-05 | 0.00679 | 0.0524 |
| f) NSD RSA | median | 0.004387 | -5.216e-05 | 0.002113 | 0.0213 |
| f) NSD RSA | mean | 0.003082 | -4.184e-05 | 0.002172 | 0.076 |
| f) Narratives RSA, 18 tasks | median | 0.5494 | 0.0003534 | 0.1446 | 0.0004 |
| f) Narratives RSA, 18 tasks | mean | 0.5402 | 0.001575 | 0.1429 | 0.0004 |
| f) Narratives RSA, 16 tasks (no Shapes) | median | 0.1548 | -0.001418 | 0.1115 | 0.0798 |
| f) Narratives RSA, 16 tasks (no Shapes) | mean | 0.1619 | -6.941e-05 | 0.1088 | 0.0683 |
| f) Nature Stories RSA | median | 0.1969 | -0.002309 | 0.1658 | 0.12 |
| f) Nature Stories RSA | mean | 0.1978 | -0.002323 | 0.1588 | 0.108 |
| g) Narratives NN k=5, depth 0.25 | median | 0.5 | 0.2929 | 0.0444 | 0.0003 |
| g) Narratives NN k=5, depth 0.25 | mean | 0.4944 | 0.2931 | 0.04397 | 0.0003 |
| g) Narratives NN k=5, depth 0.50 | median | 0.5 | 0.2929 | 0.04526 | 0.0004 |
| g) Narratives NN k=5, depth 0.50 | mean | 0.5014 | 0.293 | 0.0444 | 0.0003 |
| g) Narratives NN k=5, depth 0.67 | median | 0.5056 | 0.2931 | 0.04477 | 0.0003 |
| g) Narratives NN k=5, depth 0.67 | mean | 0.5005 | 0.2932 | 0.04381 | 0.0003 |
| g) Narratives NN k=5, depth 0.75 | median | 0.4889 | 0.2933 | 0.04555 | 0.0004 |
| g) Narratives NN k=5, depth 0.75 | mean | 0.4917 | 0.2933 | 0.04517 | 0.0004 |
| g) Nature Stories NN k=3, depth 0.25 | median | 0.5152 | 0.2993 | 0.06986 | 0.0025 |
| g) Nature Stories NN k=3, depth 0.25 | mean | 0.5189 | 0.2994 | 0.06855 | 0.0018 |
| g) Nature Stories NN k=3, depth 0.50 | median | 0.4848 | 0.2989 | 0.07066 | 0.0088 |
| g) Nature Stories NN k=3, depth 0.50 | mean | 0.4798 | 0.2995 | 0.06846 | 0.0062 |
| g) Nature Stories NN k=3, depth 0.67 | median | 0.4848 | 0.299 | 0.07228 | 0.0103 |
| g) Nature Stories NN k=3, depth 0.67 | mean | 0.4861 | 0.2995 | 0.06969 | 0.0052 |
| g) Nature Stories NN k=3, depth 0.75 | median | 0.4848 | 0.2992 | 0.07241 | 0.01 |
| g) Nature Stories NN k=3, depth 0.75 | mean | 0.4823 | 0.2994 | 0.07009 | 0.0058 |
| Narratives RSA, depth 0.25 | median | 0.5449 | 0.000237 | 0.1491 | 0.0006 |
| Narratives RSA, depth 0.25 | mean | 0.5405 | 0.00138 | 0.1499 | 0.0008 |
| Narratives RSA, depth 0.50 | median | 0.5498 | 0.0005997 | 0.1383 | 0.0005 |
| Narratives RSA, depth 0.50 | mean | 0.5524 | 0.001228 | 0.1381 | 0.0005 |
| Narratives RSA, depth 0.67 | median | 0.5623 | 0.001096 | 0.1362 | 0.0002 |
| Narratives RSA, depth 0.67 | mean | 0.5635 | 0.001233 | 0.1361 | 0.0002 |
| Narratives RSA, depth 0.75 | median | 0.5703 | 0.0003183 | 0.142 | 0.0003 |
| Narratives RSA, depth 0.75 | mean | 0.5675 | 0.00137 | 0.1421 | 0.0004 |
| Nature Stories RSA, depth 0.25 | median | 0.2477 | -0.002087 | 0.1449 | 0.0423 |
| Nature Stories RSA, depth 0.25 | mean | 0.2399 | -0.002185 | 0.1419 | 0.0434 |
| Nature Stories RSA, depth 0.50 | median | 0.2237 | -0.0024 | 0.1498 | 0.0677 |
| Nature Stories RSA, depth 0.50 | mean | 0.2196 | -0.002286 | 0.1461 | 0.0655 |
| Nature Stories RSA, depth 0.67 | median | 0.2321 | -0.002632 | 0.1566 | 0.0674 |
| Nature Stories RSA, depth 0.67 | mean | 0.2168 | -0.002607 | 0.1498 | 0.0738 |
| Nature Stories RSA, depth 0.75 | median | 0.2214 | -0.002815 | 0.1568 | 0.0792 |
| Nature Stories RSA, depth 0.75 | mean | 0.2398 | -0.00268 | 0.1507 | 0.0562 |

### 5.2 Null distribution of the number of significant models

Each relabelling r is taken in turn as if it were the data: model m gets
p = #{r' : null[r', m] >= null[r, m]}/R (its rank among its own 10,000 null values, itself
included), and the models with p < 0.05, and with BH q < 0.05 across the family, are counted. The
columns are the fractions of the 10,000 relabellings in which the count is 0, at least 1, at least
the observed count, and equal to the number of models. A fraction of 0.0000 means 0 of 10,000
(i.e. below 1/10,000); where the observed count is 0 the "at least observed" fraction is 1 by
definition.

| family | count of models with | observed count | null: count = 0 | null: count ≥ 1 | null: count ≥ observed | null: count = all models |
|---|---|---|---|---|---|---|
| a) Caption-Scene NN k=5 | p < 0.05 | 12 of 38 | 0.5742 | 0.4258 | 0.0311 | 0.0000 |
| a) Caption-Scene NN k=5 | q < 0.05 | 0 of 38 | 0.9735 | 0.0265 | 1.0000 | 0.0000 |
| a) Caption-Scene NN k=25 | p < 0.05 | 38 of 38 | 0.5992 | 0.4008 | 0.0000 | 0.0000 |
| a) Caption-Scene NN k=25 | q < 0.05 | 38 of 38 | 0.9712 | 0.0288 | 0.0000 | 0.0000 |
| a) Caption-Scene NN k=125 | p < 0.05 | 38 of 38 | 0.5566 | 0.4434 | 0.0000 | 0.0000 |
| a) Caption-Scene NN k=125 | q < 0.05 | 38 of 38 | 0.9676 | 0.0324 | 0.0000 | 0.0000 |
| b) NSD NN k=5 | p < 0.05 | 0 of 14 | 0.7428 | 0.2572 | 1.0000 | 0.0000 |
| b) NSD NN k=5 | q < 0.05 | 0 of 14 | 0.9697 | 0.0303 | 1.0000 | 0.0000 |
| b) NSD NN k=25 | p < 0.05 | 0 of 14 | 0.7825 | 0.2175 | 1.0000 | 0.0012 |
| b) NSD NN k=25 | q < 0.05 | 0 of 14 | 0.9673 | 0.0327 | 1.0000 | 0.0012 |
| b) NSD NN k=125 | p < 0.05 | 0 of 14 | 0.7105 | 0.2895 | 1.0000 | 0.0001 |
| b) NSD NN k=125 | q < 0.05 | 0 of 14 | 0.9616 | 0.0384 | 1.0000 | 0.0001 |
| c) Narratives NN k=5, 18 tasks | p < 0.05 | 23 of 24 | 0.7956 | 0.2044 | 0.0017 | 0.0009 |
| c) Narratives NN k=5, 18 tasks | q < 0.05 | 23 of 24 | 0.9804 | 0.0196 | 0.0016 | 0.0009 |
| d) Narratives NN k=5, 16 tasks (no Shapes) | p < 0.05 | 17 of 24 | 0.7918 | 0.2082 | 0.0139 | 0.0010 |
| d) Narratives NN k=5, 16 tasks (no Shapes) | q < 0.05 | 14 of 24 | 0.9808 | 0.0192 | 0.0120 | 0.0010 |
| e) Nature Stories NN k=3 | p < 0.05 | 12 of 24 | 0.7669 | 0.2331 | 0.0121 | 0.0001 |
| e) Nature Stories NN k=3 | q < 0.05 | 3 of 24 | 0.9810 | 0.0190 | 0.0127 | 0.0001 |
| f) Caption-Scene RSA | p < 0.05 | 9 of 38 | 0.5142 | 0.4858 | 0.0575 | 0.0000 |
| f) Caption-Scene RSA | q < 0.05 | 2 of 38 | 0.9660 | 0.0340 | 0.0213 | 0.0000 |
| f) NSD RSA | p < 0.05 | 4 of 14 | 0.6455 | 0.3545 | 0.0423 | 0.0000 |
| f) NSD RSA | q < 0.05 | 0 of 14 | 0.9579 | 0.0421 | 1.0000 | 0.0000 |
| f) Narratives RSA, 18 tasks | p < 0.05 | 24 of 24 | 0.8564 | 0.1436 | 0.0069 | 0.0069 |
| f) Narratives RSA, 18 tasks | q < 0.05 | 24 of 24 | 0.9732 | 0.0268 | 0.0069 | 0.0069 |
| f) Narratives RSA, 16 tasks (no Shapes) | p < 0.05 | 7 of 24 | 0.7342 | 0.2658 | 0.0621 | 0.0000 |
| f) Narratives RSA, 16 tasks (no Shapes) | q < 0.05 | 0 of 24 | 0.9714 | 0.0286 | 1.0000 | 0.0000 |
| f) Nature Stories RSA | p < 0.05 | 7 of 24 | 0.7907 | 0.2093 | 0.0636 | 0.0012 |
| f) Nature Stories RSA | q < 0.05 | 1 of 24 | 0.9743 | 0.0257 | 0.0257 | 0.0012 |
| g) Narratives NN k=5, depth 0.25 | p < 0.05 | 24 of 24 | 0.8334 | 0.1666 | 0.0031 | 0.0031 |
| g) Narratives NN k=5, depth 0.25 | q < 0.05 | 24 of 24 | 0.9801 | 0.0199 | 0.0031 | 0.0031 |
| g) Narratives NN k=5, depth 0.50 | p < 0.05 | 24 of 24 | 0.8332 | 0.1668 | 0.0016 | 0.0016 |
| g) Narratives NN k=5, depth 0.50 | q < 0.05 | 24 of 24 | 0.9796 | 0.0204 | 0.0016 | 0.0016 |
| g) Narratives NN k=5, depth 0.67 | p < 0.05 | 24 of 24 | 0.8276 | 0.1724 | 0.0011 | 0.0011 |
| g) Narratives NN k=5, depth 0.67 | q < 0.05 | 24 of 24 | 0.9795 | 0.0205 | 0.0011 | 0.0011 |
| g) Narratives NN k=5, depth 0.75 | p < 0.05 | 24 of 24 | 0.8425 | 0.1575 | 0.0017 | 0.0017 |
| g) Narratives NN k=5, depth 0.75 | q < 0.05 | 24 of 24 | 0.9808 | 0.0192 | 0.0017 | 0.0017 |
| g) Nature Stories NN k=3, depth 0.25 | p < 0.05 | 23 of 24 | 0.7757 | 0.2243 | 0.0013 | 0.0004 |
| g) Nature Stories NN k=3, depth 0.25 | q < 0.05 | 18 of 24 | 0.9834 | 0.0166 | 0.0030 | 0.0004 |
| g) Nature Stories NN k=3, depth 0.50 | p < 0.05 | 17 of 24 | 0.7793 | 0.2207 | 0.0083 | 0.0006 |
| g) Nature Stories NN k=3, depth 0.50 | q < 0.05 | 14 of 24 | 0.9804 | 0.0196 | 0.0076 | 0.0006 |
| g) Nature Stories NN k=3, depth 0.67 | p < 0.05 | 20 of 24 | 0.7764 | 0.2236 | 0.0050 | 0.0007 |
| g) Nature Stories NN k=3, depth 0.67 | q < 0.05 | 13 of 24 | 0.9812 | 0.0188 | 0.0102 | 0.0007 |
| g) Nature Stories NN k=3, depth 0.75 | p < 0.05 | 17 of 24 | 0.8026 | 0.1974 | 0.0087 | 0.0003 |
| g) Nature Stories NN k=3, depth 0.75 | q < 0.05 | 15 of 24 | 0.9801 | 0.0199 | 0.0067 | 0.0003 |
| Narratives RSA, depth 0.25 | p < 0.05 | 24 of 24 | 0.9022 | 0.0978 | 0.0233 | 0.0233 |
| Narratives RSA, depth 0.25 | q < 0.05 | 24 of 24 | 0.9705 | 0.0295 | 0.0233 | 0.0233 |
| Narratives RSA, depth 0.50 | p < 0.05 | 24 of 24 | 0.8845 | 0.1155 | 0.0147 | 0.0147 |
| Narratives RSA, depth 0.50 | q < 0.05 | 24 of 24 | 0.9734 | 0.0266 | 0.0147 | 0.0147 |
| Narratives RSA, depth 0.67 | p < 0.05 | 24 of 24 | 0.8794 | 0.1206 | 0.0129 | 0.0129 |
| Narratives RSA, depth 0.67 | q < 0.05 | 24 of 24 | 0.9710 | 0.0290 | 0.0129 | 0.0129 |
| Narratives RSA, depth 0.75 | p < 0.05 | 24 of 24 | 0.8826 | 0.1174 | 0.0159 | 0.0159 |
| Narratives RSA, depth 0.75 | q < 0.05 | 24 of 24 | 0.9720 | 0.0280 | 0.0159 | 0.0159 |
| Nature Stories RSA, depth 0.25 | p < 0.05 | 10 of 24 | 0.7997 | 0.2003 | 0.0453 | 0.0021 |
| Nature Stories RSA, depth 0.25 | q < 0.05 | 1 of 24 | 0.9738 | 0.0262 | 0.0262 | 0.0021 |
| Nature Stories RSA, depth 0.50 | p < 0.05 | 5 of 24 | 0.7955 | 0.2045 | 0.0823 | 0.0012 |
| Nature Stories RSA, depth 0.50 | q < 0.05 | 0 of 24 | 0.9744 | 0.0256 | 1.0000 | 0.0012 |
| Nature Stories RSA, depth 0.67 | p < 0.05 | 5 of 24 | 0.7859 | 0.2141 | 0.0778 | 0.0005 |
| Nature Stories RSA, depth 0.67 | q < 0.05 | 0 of 24 | 0.9740 | 0.0260 | 1.0000 | 0.0005 |
| Nature Stories RSA, depth 0.75 | p < 0.05 | 7 of 24 | 0.7988 | 0.2012 | 0.0649 | 0.0021 |
| Nature Stories RSA, depth 0.75 | q < 0.05 | 0 of 24 | 0.9754 | 0.0246 | 1.0000 | 0.0021 |

Reading aid, not requested: under the null at least one model has p < 0.05 in 14-49% of the
relabellings of a final-layer family, but at least one has q < 0.05 in only 1.9-4.2%, so BH keeps
its level under this dependence; and when the count is not 0 it is often large (Narratives RSA:
all 24 models have q < 0.05 in 0.69% of the relabellings).

## How each number was obtained

Script: `workflow/additional_tests/model_dependence/scripts/model_dependence.py` (rules in
`workflow/additional_tests/model_dependence/Snakefile`), run once per dataset and layer; outputs in
`results/tests/model_dependence/`. This report's tables are those three TSV files reformatted
(rounding only).

| Number | Source |
|---|---|
| Observed statistic, NN, all units | **read**: `all_model_brain_alignment_scores.tsv` (average common neighbours x number of units = integer total) |
| Observed statistic, RSA, all units | **computed now** from the embeddings by the script and required to equal the published `observed_spearman_coefficient` within 1e-5 (final layer: no difference at six digits) |
| p, all units (NN and RSA) | **read**: published p-values; the script stops if they are not those of the null it uses (NN and RSA: equal within 1e-5, the rounding of the tables) |
| NN null (all units), hence null mean, null SD, enrichment | **read** from the saved per-relabelling Parquet files and summed over units by the script; the null mean equals the published one (differences below 1e-6, the rounding of the tables) |
| RSA null (all units), hence null mean, null SD | **computed now** by the script with the pipeline's permutation stream; null mean and SD equal the published ones for all 100 final-layer tests |
| Everything for the families without Shapes (d, and Narratives RSA without Shapes) | **computed now** by the script from the embeddings and the brain matrix; NN part identical to the existing `shapes_checks` table |
| q, Simes p, counts, medians and ranges | **computed now** by the script from the p-values above |
| Section 4 (correlations), section 5 (single tests, count nulls) | **computed now** by the script from the null matrices |

Recomputation cost: the 12 runs took under 3 minutes of wall time in total, three in parallel on
CPU (about 7 CPU-minutes; Caption-Scene and NSD under 3 minutes each, the others 6-17 seconds
each). Nothing was approximated.

## What could not be done, and caveats

1. **Run through Snakemake on 2026-12-15.** The tables of 2026-12-14 were produced by running
   the rule's commands by hand, because my account could not start the project's Snakemake.
   Once that was fixed the test was run with the project's Snakemake (16 jobs): first on the
   unchanged results, giving byte-identical tables, then again after the tie correction.
2. **RSA ties** (section 2, point 4): corrected on 2026-12-15 for Narratives and Nature Stories,
   and later the same day the RSA test of Caption-Scene and NSD was recomputed as well. With
   499,500 pairs their model-level coefficients cannot tie in practice: no model-level count or
   p-value of these two datasets changed, so no number of this report did. The per-unit RSA p-values
   (not used in this report) changed more than the per-model ones, because a unit has few
   values: by up to 0.016 on Nature Stories and 0.006 on Narratives.
3. **Agreement with the existing project table**: for Narratives RSA without Shapes the 24
   p-values here equal those of `results/tests/narratives_dependencies/model_level_leave_out.tsv`
   (before the correction `gemma_2b` differed by one count, 0.266073 against 0.265973).
4. The dependence analysis covers the Spearman similarity and the whole cortex only (not cosine or
   Pearson similarity, not the language or visual regions); the same script could be pointed at
   them, at a comparable cost.
5. The count nulls of section 5.2 use rank/R for the p-value of a relabelling (the relabelling
   itself included), not (1 + b)/(1 + R); with R = 10,000 the difference is below 0.0001 per
   p-value.
