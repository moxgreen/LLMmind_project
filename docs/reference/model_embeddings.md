# Model embeddings: how each stimulus becomes one vector

> *Written with AI assistance (Claude Code). See [`docs/AI_USAGE.md`](../AI_USAGE.md).*

This page describes how `workflow/llm_nearest_neighbours/scripts/get_embeddings.py` turns each
stimulus into one embedding vector per model. These vectors are the model-side representations
whose nearest neighbours are compared with the brain's. Use it as the source for the methods
section. For how to *configure* the chunk length, see section 3 of
[`running_and_troubleshooting.md`](../guides/running_and_troubleshooting.md).

## 1. Stimuli

- One file per stimulus in the dataset's `stimuli_dir` (`config/config.yaml`), read in sorted
  file-name order. The stimulus name is the file name without its extension.
- Stimuli listed in the dataset's `excluded_stimuli` file are skipped. The ISC side applies the
  same file, so both sides cover exactly the same stimuli (checked when the alignment is computed).
- Text stimuli are `.txt` files, read as UTF-8. Image stimuli are `.bmp`, `.jpeg`, `.jpg`, `.png`,
  `.tif`, `.tiff` or `.webp` files. A directory must contain only one of the two kinds.

## 2. Loading the models

- Every model is loaded with `transformers.AutoModel` (the base model, without any language-model,
  classification or projection head) from the local copy in `resources/models/{model}`.
- Weights are loaded in the dtype stored in the checkpoint (`dtype="auto"`), except for the models
  with a `quantization_method` in the config. These are loaded with `bitsandbytes`, in 8 bit
  (`gemma2_9b`, `gemma3_12b`, `gemma4_12b`, `openllama_13b`) or 4 bit (`gemma2_27b`, `gemma3_27b`,
  `gemma4_31b`), so that they fit on one 24 GB GPU.
- All forward passes run in inference mode. Each vector is stored as `float32`.
- With `--random_initialisation_seed <seed>` (used only by the untrained-models test, see
  [`additional_tests.md`](../guides/additional_tests.md)), the trained weights are not read: the
  model is built from its configuration (`AutoModel.from_config`, in the checkpoint's dtype) with
  the library's standard random initialisation after `torch.manual_seed(<seed>)`; a `timm` model
  is created with `pretrained=False`. The tokenizer or image processor is still the trained one,
  and everything else (layer, pooling, chunking) is unchanged. The option cannot be combined with
  quantization.

## 3. Language models (text stimuli)

1. **Tokenisation.** The whole text is tokenised once, without special tokens.
2. **Chunks.** The tokens are split into chunks of at most `max_chunk_length − 1` tokens
   (`max_chunk_length` = 2048 in the config, the same for every language model), overlapping by
   `chunk_overlap` = 256 tokens (config). Chunking stops at the first chunk that reaches the end of the text, so a text that
   fits in one chunk gets exactly one.
3. **BOS token.** If the tokenizer defines a beginning-of-sequence (BOS) token, it is added in
   front of every chunk, so each chunk has at most `max_chunk_length` tokens. All the configured
   tokenizers (BLOOMZ, Gemma 1–4, OpenLLaMA) define one.
4. **Chunk vector.** The chunk is run through the model, and its vector is the **mean of one
   layer's hidden states over all its tokens, including the BOS token** (`pooling: language: avg`
   in the config). The layer is the last one unless `relative_depth` is set (see "Which layer"
   below).
5. **Stimulus vector.** The mean of the chunk vectors, weighted by the number of text tokens in
   each chunk (the BOS token is not counted). Tokens in an overlap therefore contribute to two
   chunks.

The number of tokens and chunks of each stimulus is stored in the `n_tokens` and `n_chunks`
columns of the embeddings file.

**Which layer.** By default (`relative_depth: null` in `config/config.yaml`) the vector comes from
the model's last hidden state. For BLOOMZ, Gemma and OpenLLaMA this is the output of the last
block after the final layer norm, i.e. the input of the next-token prediction head. When
`relative_depth` is a fraction *f* in (0, 1], the `get_embeddings` rule passes
`--relative_depth f`, the model also returns the hidden state after every block, and the vector
comes from block *k* = *f*·*L* rounded to the nearest integer, halves up (*L* = number of blocks;
block 0 is the token embeddings). When *k* = *L* the vector is the default one (the model's last
hidden state). An intermediate block comes before the model's final norm, so before pooling every
token of it is passed through that norm (`ln_f` for BLOOMZ, `norm` for Gemma), as the model does
after its last block: each token then counts with the same scale in the mean, and a few very large
tokens cannot dominate it. Gemma 3n keeps four parallel streams of its hidden state ("AltUp") until
after its last block; at an intermediate block only stream 0 is kept, the one its attention and
feed-forward blocks update (streams 1–3 are cheaper predicted copies in projected coordinates).
Pooling does not change. The final norm is the model's `ln_f` (BLOOM) or `norm` (LLaMA, Gemma)
layer; a model with neither, read at an intermediate depth, stops with an error naming it. The
normalisation and the Gemma 3n stream were checked on small randomly initialised BLOOM, LLaMA,
Gemma, Gemma 3 and Gemma 3n models (*f* = 1 gives the default vector; *f* = 0.5 the mean of the
normalised tokens). On the real checkpoints, a run at *f* = 1 gave exactly the default vectors for
the 21 BLOOMZ and Gemma models on Narratives and Nature Stories, quantised Gemma models included;
the intermediate depths of the real models ran without errors but have no reference to be compared
with.

`relative_depth` is set only for the layer-depth test: `workflow/additional_tests/layer_depth/Snakefile`
runs the main workflow once per depth listed in `config/layer_depth.yaml` (25%, 50%, 67%
and 75%), on the 24 language models of the main analysis (five BLOOMZ, 16 enabled Gemma, three
OpenLLaMA), on Narratives and Nature Stories (how to run it:
[additional-tests guide](../guides/additional_tests.md), section 1). The last layer is not run by
the test: its vectors, and therefore all its scores and p-values, are those of the main pipeline,
so the final-layer reference is the main `results/tsv_summaries/` as they are, with the same
models and the same Benjamini-Hochberg families.
Vision models are left out by design, not because their embeddings cannot be read at another
depth. The depths come from brain-encoding studies of decoder language models (below), which
give no reason to pick a depth for vision encoders (ViT, CLIP, DINOv2), and the test runs only
on the two text datasets. The code would also need a change first: `embed_image()` already
requests the hidden states and CLS pooling works at any block, but at an intermediate depth
`final_norm()` looks only for a module named `ln_f` or `norm` (on the model or its
`language_model`). DINOv2 names its final norm `layernorm`, and the timm ViTs (CLIP, i21k) loaded
through `AutoModel` probably keep theirs under `timm_model`, so every vision model would stop
with the "no final norm" error. Neither the timm module path nor the hidden states the timm
wrapper returns have been checked.
The BLOOMZ models have
24 blocks (560m, 1b1, 1b7; *k* = 18) or 30 (3b, 7b1; *k* = 23) and the OpenLLaMA models 26, 32 or
40 (3b, 7b, 13b; *k* = 20, 24, 30), read from their local `config.json`. The depth was fixed before any result was seen, from brain-encoding studies of
decoder language models. Antonello, Vaidya & Huth (2023, arXiv:2305.11863, section 3.1) find that
"the OPT models have maximum performance with layers that are roughly 3/4 into the model" (their
best model reads layer 33 of 48 of OPT-30B, about 69%), while their LLaMA models peak "in
relatively early layers" (layer 18 of 60 for LLaMA-33B); 75% therefore rests on OPT, not on every
family. Caucheteux & King (2022, *Commun. Biol.* 5, 134) find that "the middle layers
systematically outperform the output", with "middle layers" defined as the layers from
*L*/2 to 3*L*/4; their example of a middle layer is "the ninth layer of a 12-layer causal
transformer", i.e. 75%. Both papers therefore place the best layer between half and three
quarters of the depth, and 75% is at the upper end of that range. A single depth fixed
in advance is used, rather than the best of several layers, because the best of more layers is
higher by chance alone and larger models have more layers, which would create a size trend by
construction (Gröger, Wen & Brbić 2026, arXiv:2602.14486, Sec. 4.2).

**Decision: the main analysis reads the last layer.** Every result of the main pipeline uses the
model's last hidden state (`relative_depth: null`); another depth is used only where a run
specifies it, as the test does. The test results below are therefore a sensitivity analysis, not
the main result.

**Layer-depth test results.** Run on 2026-11-20 and again from the test's own Snakefile on
2026-11-23 (node5, identical tables), with the per-token normalisation and the cap of section 5;
the three OpenLLaMA models were added on 2026-11-27 without recomputing the other 21. 24 models
(5 BLOOMZ, 16 Gemma, 3 OpenLLaMA), depths 25/50/67/75% from the test and the last layer from the
main results. No correction across depths, similarity types or families. Outputs:
`results/tests/layer_depth/depth_<D>/results/tsv_summaries/`, and the model-size table of every
depth and of the last layer, `results/tests/layer_depth/model_size_within_family_spearman.tsv`.

- **Narratives, Spearman RSA by depth** (mean over models, similarity types, whole cortex and
  language region; 25 / 50 / 67 / 75% and the last layer):

  | Family | 25% | 50% | 67% | 75% | Last layer |
  |---|---|---|---|---|---|
  | BLOOMZ | 0.497 | 0.526 | 0.527 | 0.517 | 0.494 |
  | Gemma | 0.508 | 0.506 | 0.514 | 0.476 | 0.470 |
  | Gemma 2 | 0.498 | 0.494 | 0.471 | 0.456 | 0.439 |
  | Gemma 3 | 0.492 | 0.492 | 0.475 | 0.465 | 0.526 |
  | Gemma 3n | 0.482 | 0.511 | 0.428 | 0.476 | 0.488 |
  | Gemma 4 | 0.479 | 0.507 | 0.471 | 0.476 | 0.536 |
  | OpenLLaMA | 0.495 | 0.504 | 0.500 | 0.492 | 0.477 |

  BLOOMZ, Gemma, Gemma 2 and OpenLLaMA align best at intermediate depths and worst at the last
  layer; Gemma 3 and Gemma 4 align best at the last layer (best depth per case: Gemma 3 21/30,
  Gemma 4 16/24, OpenLLaMA 2/18). No single relative depth suits every architecture. Local
  alignment (5 nearest neighbours) is flatter, highest at 25–67% for every family except Gemma 3n.
- **Narratives, significance:** RSA p < 0.05 in every case at every depth; local alignment
  p < 0.05 in 93 / 95 / 92 / 85% of cases at 25–75%, against 73% at the last layer.
- **Model size:** the main pipeline's model-size analysis, run at every depth
  ([`statistics.md`](statistics.md), section 8, "Model size"): within-family Spearman's ρ of
  whole-cortex enrichment against parameter count, for the five families with at least three
  models (BLOOMZ, Gemma 2, Gemma 3, Gemma 4, OpenLLaMA), three similarity types and the largest
  *k*; 15 values per dataset and depth. Of the 30 family–similarity combinations (15 per
  dataset), only two keep the same sign at every depth and at the last layer, both negative:
  Gemma 2 under Spearman similarity on Narratives and OpenLLaMA under Spearman similarity on
  Nature Stories (three models each). The sign often changes between similarity types at one
  depth. Number of positive ρ out of 15 (the others are negative or zero):

  | Dataset | 25% | 50% | 67% | 75% | Last layer |
  |---|---|---|---|---|---|
  | Narratives (*k* = 5) | 8 | 5 | 6 | 3 | 10 |
  | Nature Stories (*k* = 3) | 7 | 3 | 5 | 8 | 4 |

  So no depth shows a consistent size trend, positive or negative. ρ is descriptive: with three
  to five models the smallest exact two-sided p-value is 0.33 to 0.017, and none is computed.
- **Nature Stories** (11 stories, RSA only): weak at every depth (RSA p < 0.05 in 19 / 10 / 12 /
  19% of cases at 25–75%, against 30% at the last layer); too few stories to support a depth
  choice.
- **Caveat.** Choosing a depth for the main analysis from these numbers would be a maximum over
  layers, the selection the fixed-depth design avoids; this is one reason the last layer is kept.

**Caveat: a few very large dimensions.** In BLOOMZ-560m, on one Narratives story, the three
largest of the 1024 dimensions hold 38% of the squared norm of the last-layer vector and 50% at
75% depth. Such dimensions dominate cosine and Pearson similarity but not Spearman similarity,
which uses ranks; the test compares the three similarity types for this reason. Every model
vector is capped before any similarity is computed (section 5), which bounds these dimensions.

**Caveat: the BOS token is included in the mean.** In many decoder models, Gemma and
Llama-style models in particular, the hidden state at the first position (here the BOS token) is
an outlier: it acts as an "attention sink" and can have a much larger norm than the other tokens.
Averaging over all tokens, BOS included, can therefore pull every stimulus vector toward the same
direction. The effect is largest for short texts, where the BOS is one of few tokens, and for the
first chunk of each text. It shrinks as texts get longer. Every stimulus of a model gets the same
treatment, but a shared offset still compresses the similarities between stimuli, and none of
the three similarity types removes it. At intermediate depths the per-token normalisation above
limits the weight of an outsized BOS, as the final norm does at the last layer; the cap of
section 5 clips what remains. The manuscript's methods state that the BOS token is included.

**Measured effect of the BOS token: no conclusion changes.** The BOS position was removed from
the mean for all 24 language models on the three language datasets. The nearest neighbours,
whole-cortex alignment and relabelling p-values were then recomputed with the pipeline's own
functions (whole cortex only; same relabelling stream, *N* = 10,000; capped vectors).
- **Method.** In a causal decoder the BOS hidden state does not depend on the text that follows,
  so it is one vector *c* per model. A one-chunk vector with *L* text tokens is (*c* + *L*·*m*)/(*L* + 1),
  where *m* is the mean over the text tokens, so *m* follows exactly from the stored vector. For
  texts of several chunks the same correction is applied with the chunk weights of the stored mean.
- **Checks.** Each check was run on two captions per model:
  - recomputing a vector reproduces the stored one within 10⁻⁷;
  - the corrected vector matches the mean computed directly without BOS within 0.6%;
  - the BOS term is 2–23% of the vector's norm;
  - cosine between the original and the BOS-free vector is 0.976–0.9999.
- **The 8-bit OpenLLaMA 13B is the exception.** In this model the BOS state changes with the text
  (by up to 62%), because 8-bit inference treats outlier features according to the whole input.
  Its BOS-free embeddings were therefore recomputed directly, by dropping position 0 from the mean
  in every chunk.
- **Results** (24 models; Benjamini-Hochberg across the models for each dataset, similarity type
  and *k*):

| Dataset | Neighbours shared with the original, median (min) | Largest change in alignment | Models with q < 0.05 |
|---|---|---|---|
| Caption Scene, *k* = 5 / 25 / 125 | 97% / 98% / 98% (89% / 91% / 94%) | 0.0012 | unchanged: 0 / 24 / 24 under every similarity type |
| Narratives, *k* = 5 | 100% (99%) | 0.011 | unchanged: 0 cosine, 0 Pearson, 23 Spearman |
| Nature Stories, *k* = 3 | 100% (100%) | < 0.0001 | unchanged: 0 cosine, 0 Pearson, 3 Spearman |

Only uncorrected p-values cross 0.05, and only on Caption Scene at *k* = 5, where no model passes
the correction either way. With p < 0.05, cosine goes from 4 to 6 models and Spearman from 9 to
11; Pearson stays at 8. Excluding the BOS token would therefore change the numbers only slightly
and no conclusion, so the pipeline keeps it. The check was run once (2026-11-26) on the outputs of
the main run of 2026-11-25 and is not part of the workflow. The Spearman RSA was not recomputed.

## 4. Vision models (image stimuli)

1. The image is converted to RGB and prepared by the model's own image processor
   (`AutoProcessor`: resizing, cropping and normalisation as defined for that checkpoint).
2. The vector is the **first (CLS) token of the last layer's hidden states**, after the model's
   final normalisation layer (`pooling: vision: cls` in the config, passed to
   `get_embeddings.py --pool`):
   - CLIP, CLIP fine-tuned on ImageNet-12k, and the ImageNet-21k ViTs are `timm` checkpoints,
     loaded through the `transformers` timm wrapper with its head removed. The hidden states are
     timm's `forward_features()` output, so the CLIP projection and the classification heads
     are **not** applied.
   - DINOv2 is loaded as `Dinov2Model`. Its CLS token after the final layer norm is the same
     vector as its `pooler_output`.

## 5. From vectors to neighbours

The embeddings file holds one row per stimulus, stored without any cap. `compute_llm_nearest_neighbours.py`
first caps the values, then normalises the vectors for the chosen similarity (L2 for cosine,
centring + L2 for Pearson, ranks + centring + L2 for Spearman), and keeps the largest configured k
nearest neighbours of each stimulus, excluding the stimulus itself.

**Cap.** As in Huh et al. 2024 (`remove_outliers` in their code, quantile 0.95), every value of a
model's vectors is clipped to ±*c*, where *c* is the mean over all stimuli of the file of each
stimulus' 95th percentile of absolute values (`capped_embedding_matrix()` and `CAP_QUANTILE` in
`workflow/libraries/compute_similarity.py`). *c* is computed on the whole embeddings file, so the
observed neighbours, the relabelled neighbours (computed on the brain's concepts only) and the
Spearman RSA all use the same cap. Brain representations are never capped. On the layer-depth
test (Narratives) the cap changed the scores by −0.02 to +0.03 on average per model family; in
Gemma 3 4B at 67% depth the largest value is about 45 900 against a cap of about 73. At the final
layer (the same vectors with and without the cap), the cap raises the
brain-model scores of the 21 BLOOMZ and Gemma models by 0.01 (nearest neighbours) and 0.02 (RSA) on average
on Narratives, and the RSA by 0.06 on average on Nature Stories (up to 0.42 in single cases,
0.08–0.17 on average for BLOOMZ and Gemma 7B), where the share of cases with p < 0.05 rises from
14% to 32%.

## 6. Sources

The content comes from the code (`get_embeddings.py`, `compute_similarity.py`,
`compute_nearest_neighbours.py`, `config/config.yaml`) and from the installed `transformers`
source (`modeling_timm_wrapper.py`, `modeling_dinov2.py`). The ImageNet-12k fine-tuning of the
`clip_i21k_ft_*` models was checked on the Hugging Face model card of
`timm/vit_base_patch16_clip_224.laion2b_ft_in12k` (an 11,821-class subset of ImageNet-22k).
The BOS figures of section 3 come from a one-off check run on node5 and the frontend on 2026-11-26.
**Not verified:** the large-dimension figures for BLOOMZ-560m come from a single story (`pieman`, run on CPU).
`hidden_states[L]` equal to the last hidden state was checked for BLOOMZ-560m only (identical
vectors with *f* = 1 and without the option). The quotations from Antonello et al. (2023) were
read on 2026-11-25 in arXiv v4 (sections 3.1–3.3), those from Caucheteux & King (2022) the same
day in the Europe PMC full text (PMC8850612). The Gröger et al. reference was identified from its
arXiv abstract; its Sec. 4.2 was not read.

## Changes

Changes to this page, oldest first. The sections above always describe the current code.

### 2026-09-30 — page written

Written to document the BOS-token pooling, after a project review found it.

### 2026-10-06 16:30 — sources moved into the page

The sources and the "not verified" note of the old attribution block became section 6, and the
block was replaced by the note under the title. The `--pool` option (from `README.md`) is now
mentioned in section 4, and the chunk-length link points to the new guide.

### 2026-10-08 09:43 — chunk overlap and pooling set in the config

The chunk overlap (256) and the pooling (`avg` for text, `cls` for images) were hard-coded in
`get_embeddings.py`; they are now the `chunk_overlap` and `pooling` keys of `config/config.yaml`,
passed by the `get_embeddings` rule. The values did not change.

### 2026-11-13 18:00 — layer read at a configurable relative depth

Section 3 now says which layer the vector comes from and describes the `relative_depth` setting
(null: last hidden state, as before; a fraction: the block at that depth), the layer-depth pilot
that sets it to 0.75 for BLOOMZ on Narratives, and why one depth is fixed in advance. Added a
caveat on the few very large dimensions of BLOOMZ vectors.

### 2026-11-19 10:00 — layer-depth pilot extended to Gemma and to four depths

Section 3 now says that the pilot covers the 16 enabled Gemma models as well as BLOOMZ, and the
depths 25%, 50%, 67% and 75% rather than 75% only.

### 2026-11-19 11:10 — Gemma 3n left out of the layer-depth pilot

Section 3 now says that the pilot runs 14 Gemma models, not 16, and why the two Gemma 3n models
are left out: their intermediate hidden states hold four parallel copies, which `get_embeddings`
cannot pool.

### 2026-11-20 12:15 — intermediate depths normalised per token, Gemma 3n back, model values capped

Section 3: an intermediate block is now passed token by token through the model's final norm
before pooling (it was pooled unnormalised, so a few very large tokens could dominate the mean);
block *L* is read from the last hidden state; Gemma 3n is read at intermediate depths through its
stream 0 and is back in the pilot (16 Gemma models). Vision models are no longer said to support
intermediate depths. Section 5: model vectors are capped before every similarity, as in Huh et al.
2024. The BOS and large-dimension caveats mention both.

### 2026-11-23 10:00 — pilot scope and check on the real checkpoints

Section 3: the pilot now covers Nature Stories as well as Narratives and the depths 25–100%, as
the pilot overlay and run script already did. The vectors read at *f* = 1 by the pilot were
compared with the main pipeline's on the real checkpoints and are identical for every model; the
page no longer says the code is untested on them. Section 5 gives the effect of the cap at the final layer on
both datasets.

### 2026-11-23 16:30 — pilot run by its own Snakefile

Section 3 says that the pilot is run by `workflow/layer_depth_pilot/Snakefile`, with the depths
listed in `config/layer_depth_pilot.yaml`.

### 2026-11-25 12:00 — evidence for the 75% depth checked

Section 3 said that brain-encoding studies of GPT-like models find the best layer near 75% of
the depth and that this still had to be checked. Antonello et al. (2023) state it for OPT only;
their LLaMA models peak early. The page now quotes what the paper says.

### 2026-11-25 15:00 — Caucheteux & King checked; Gröger et al. identified

Section 3 now quotes Caucheteux & King (2022), read in the Europe PMC full text: their "middle
layers" are *L*/2 to 3*L*/4, so 75% is the upper end of the range both cited papers support. The
"Gröger et al." citation now gives the paper (arXiv:2602.14486), identified from its abstract.

### 2026-11-25 16:30 — last layer kept; pilot results recorded

The developer decided that the main analysis keeps the last layer, with other depths used only
where a run specifies them. Section 3 states this and now records the results of the layer-depth
pilot (normalised, capped sweep of 2026-11-20, reproduced by the pilot Snakefile on 2026-11-23),
which until now were only in the project's working notes.

### 2026-11-25 17:30 — pilot Snakefile path

Section 3: the pilot's Snakefile moved to `workflow/additional_tests/layer_depth_pilot/`, with the
other tests outside the main pipeline; how to run it is in
[`additional_tests.md`](../guides/additional_tests.md).

### 2026-11-26 14:45 — effect of the BOS token measured

Section 3 used to say that excluding the BOS token had not been tried, and section 6 that the BOS
outlier had not been measured. Both now report a one-off check on all 24 language models. Removing
the BOS token keeps 89–100% of the nearest neighbours and changes alignment by at most 0.011. Every
model that is significant after correction stays significant, so the pipeline keeps the BOS token.

### 2026-11-26 16:40 — the pilot no longer runs the last layer

Section 3: the pilot runs 25%, 50%, 67% and 75% only. Its 100% run had the same embeddings and
exactly the same summary tables as the main results for its 21 models (every value of the four
tables checked), so the final-layer reference is now taken from the main results. The pilot
results are unchanged. Section 5 now describes the cap comparison at the final layer without
referring to the 100% run.

### 2026-11-27 11:45 — OpenLLaMA added to the pilot

Section 3: the pilot now covers all 24 language models, the three OpenLLaMA models included
(their blocks and the depths read are given), and its final-layer reference is the main results
as they are. The depth table gains an OpenLLaMA row and names its last column "Last layer"; the
significance shares, the pooled size trend (now over 24 models) and the Nature Stories shares are
recomputed, and the OpenLLaMA size trend is added. The final norm used at intermediate depths is
described as any `ln_f` or `norm` layer, which includes LLaMA, instead of BLOOMZ and Gemma only.

### 2026-11-27 13:40 — layer-depth test

Sections 3 and 5 call the layer-depth pilot the layer-depth test; its file and directory names are unchanged.

### 2026-11-27 15:25 — layer-depth file and directory names without "pilot"

The test's Snakefile is now `workflow/additional_tests/layer_depth/Snakefile`, its settings
`config/layer_depth.yaml`, its rule `run_layer_depth` and its outputs
`results/tests/layer_depth_<D>/`; every path, command and rule name above follows.

### 2026-11-30 10:40 — model size at every depth from the test

Section 3: the size trends by depth now come from the layer-depth test, which runs the main
pipeline's model-size analysis at every depth (within-family Spearman's ρ of whole-cortex
enrichment, descriptive). They replace the earlier results computed by one-off scripts that are
not in the repository (RSA against size with exact permutation p-values, a Gemma 3 decrease in
the language region at 67–75%, a pooled trend over the 24 models), which could not be rerun. The
sentence on permutation p-values in the results introduction is removed.

### 2026-11-30 12:00 — size trends by depth: two families keep their sign

Section 3, "Model size": the statement that no family keeps the same sign across depths was
wrong. Two family–similarity combinations have a negative ρ at every depth and at the last layer:
Gemma 2 under Spearman similarity on Narratives and OpenLLaMA under Spearman similarity on Nature
Stories. The counts of positive ρ were checked and are unchanged.

### 2026-11-30 14:30 — why the layer-depth test leaves out vision models

Section 3: a paragraph explains that vision models are left out of the layer-depth test by
design (the depths rest on studies of decoder language models; the test uses only text
datasets), and that `final_norm()` would not find the final norm of DINOv2 or the timm ViTs, so
an intermediate depth would currently fail for them.

### 2026-12-10 17:10 — layer-depth results in one folder

Section 3: the output paths of the layer-depth test now sit in one folder,
`results/tests/layer_depth/` (`depth_<D>/` per depth, `model_size_within_family_spearman.tsv` for
the combined table).

### 2026-12-14 17:00 — random initialisation option

Section 2: `get_embeddings.py` can build a model with random weights for the untrained-models
test; the main pipeline does not use the option.
