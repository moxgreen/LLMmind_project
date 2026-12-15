# 2026-12-14 — changes for users

> *Written with AI assistance (Claude Code). See [`docs/AI_USAGE.md`](../../AI_USAGE.md).*

- One-off Shapes checks recorded in the statistics reference (documentation)
- Working copy of the advisor's manuscript (documentation)
- The Shapes checks have their own test (new feature, refactor, removal, documentation)
- Regional crossover at every neighbourhood size (new feature, documentation)
- Narratives nearest-neighbour test with related tasks controlled (new feature, documentation)
- Caption Scene test with untrained models (new feature, refactor, documentation)
- Solved items of the advisor's to-do index tracked (documentation)
- Untrained-models result added to the index of solved items (documentation)
- Dependence between the models of a family: new additional test (new feature, refactor, documentation)

---

## 10:40 — One-off Shapes checks recorded in the statistics reference

Kind: documentation

The statistics reference (`docs/reference/statistics.md`, section 8) now describes the four checks
of 10 December on what sets the two Shapes tasks of Narratives apart: the ISC on the story only
instead of the whole scan, who the Shapes participants were, how the tasks were acquired, and where
in the cortex the Shapes ISC is unusually high. These checks were run once by a script that was not
kept, so their numbers cannot be reproduced from the repository and should not be used in the
manuscript until the workflow computes them. No result changed.

---

## 11:20 — Working copy of the advisor's manuscript

Kind: documentation

`llmmind_paper_temp/` now holds a working copy of the advisor's rewritten manuscript, on a local
branch that is not pushed anywhere. It is ignored by this project's git. Every change made there
is recorded, with its reason, in `llmmind_paper_temp/CHANGELOG_jonas.md`, which also lists the
changed sections that have not been reviewed yet.

---

## 15:30 — The Shapes checks have their own test

Kind: new feature, refactor, removal, documentation

The three checks on the two Shapes tasks of Narratives that the workflow computes are now one
additional test, run with

```bash
snakemake -s workflow/additional_tests/shapes_checks/Snakefile --use-conda --cores <N>
```

Its results are in `results/tests/shapes_checks/`, one folder per check:

- `similarity/`: new heatmaps of how similar every pair of the 18 tasks is, one small 18 × 18
  panel for the brain and for each of the 24 language models, with the Shapes rows and columns
  framed in white; and the same line plots as before (the ones in the manuscript draft);
- `duration_length_controls/`: the duration and length controls on the 16 tasks without Shapes;
- `nearest_neighbours/`: the nearest-neighbour test with and without Shapes, and its enrichment
  plots.

What changed elsewhere:

- The Narratives dependency test now covers only its own checks (restricted permutations,
  leave-out RSA, how far each task stands apart) and draws no pictures.
- The duration and length test analyses all stories only; its tables no longer have a `check`
  column.
- The four checks that no script of the project computes (time window, participants,
  acquisition, per-parcel ISC profile) were removed from the statistics reference.

None of the numbers changed. The additional-tests guide has a new section 7 that describes the
test.

---

## 16:05 — Regional crossover at every neighbourhood size

Kind: new feature, documentation

The regional crossover test now reports its results at every neighbourhood size of each dataset
(5, 25 and 125 on Caption Scene and NSD), not only at the largest. Its result files carry the size
in their name, for example `regional_crossover_caption_scene_25NN.tsv`. On Caption Scene, both
model classes align more in the visual region than in the language region at every size, but the
language models beat the vision models there only at the largest size; at size 25 the two are
about equal. The results and their limits are in `docs/reference/regional_crossover.md`.

---

## 16:30 — Narratives nearest-neighbour test with related tasks controlled

Kind: new feature, documentation

A new additional test, `narratives_block_neighbours`, checks whether the local (nearest-neighbour)
alignment of Narratives holds once related tasks (same story, speaker or production source) are
taken into account. It does not: the neighbours that brain and models share are almost all pairs
of related tasks, which both place close together, and when each task's related tasks are left out
of its possible neighbours no model remains significant after correction. Run it with
`snakemake -s workflow/additional_tests/narratives_block_neighbours/Snakefile --use-conda --cores 1`;
how it works and the results are in `docs/guides/additional_tests.md` (section 8) and
`docs/reference/statistics.md` (section 8).

---

## 16:16 — Solved items of the advisor's to-do index tracked

Kind: documentation

`llmmind_paper_temp/notes/INDICE-risolto.md` lists the items of the advisor's to-do index
(`notes/INDICE-da-fare.md`) that have been solved, fully or in part: how each was solved, what
result it gave, and what is still left. Add to it whenever another item is solved.

---

## 17:00 — Caption Scene test with untrained models

Kind: new feature, refactor, documentation

A new additional test, `untrained_models`, asks whether the Caption Scene alignment needs trained
models. It embeds the Caption Scene captions or images again with four models (BLOOMZ-3B,
Gemma 2 2B, DINOv2-S, ViT-S/16 ImageNet-21K) whose weights are random, keeping everything else
the same, and runs the usual nearest-neighbour test on them beside the trained models. The
embedding step needs a GPU. Run it with
`snakemake -s workflow/additional_tests/untrained_models/Snakefile --use-conda --cores 1`;
settings are in `config/untrained_models.yaml`, details in `docs/guides/additional_tests.md`
(section 9). The main pipeline's results do not change.

First result (one random seed, whole cortex): the random vision models are at chance at
neighbourhood size 25, while the random language models keep about half of the trained models'
alignment; at size 125 all four random models are slightly above chance. Details in
`docs/reference/statistics.md`, section 8, "Models with random weights".

---

## 17:56 — Untrained-models result added to the index of solved items

Kind: documentation

`llmmind_paper_temp/notes/INDICE-risolto.md` now also records the control with untrained models
on Caption Scene: how it was run, its results, and what is still to do.

---

## 19:20 — Dependence between the models of a family

Kind: new feature, refactor, documentation

A new additional test, `model_dependence`, measures how far the tests of the models of one family
repeat one another. All models of a dataset are tested against the same brain data with the same
10,000 relabellings, and the models are similar, so "24 of 24 models are significant" is much less
than 24 independent results. For every family (Spearman similarity, whole cortex) the test gives:

- how correlated the models' chance scores are (for the language models the typical correlation
  is 0.6–0.9);
- one test for the whole family, on the median (and the mean) score of the models;
- how often chance alone gives as many significant models as observed;
- a table with each model's score, chance mean and spread, p and q.

Run it with
`snakemake -s workflow/additional_tests/model_dependence/Snakefile --use-conda --cores <N>`
(a few minutes); the tables are in `results/tests/model_dependence/`. Method and results:
`docs/reference/statistics.md`, section 8, "Dependence between the models of a family"; how to
run it and the columns of the tables: `docs/guides/additional_tests.md`, section 10.

Main results: the single test confirms the Caption Scene neighbours at sizes 25 and 125, the
Narratives and Nature Stories neighbours and the Narratives RSA; it does not confirm the Caption
Scene and Nature Stories RSA. Without the Shapes tasks the Narratives neighbours hold (p = 0.011)
and the Narratives RSA does not (p = 0.080).

Nothing in the main pipeline changes and no existing result is recomputed.
