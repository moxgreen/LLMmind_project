# 2026-12-10 — developer changelog

> *Written with AI assistance (Claude Code). See [`docs/AI_USAGE.md`](../../AI_USAGE.md).*

- New reference page: workflow implementation and script inventory (documentation)

---

## 12:00 — New reference page: workflow implementation and script inventory

Kind: documentation

- New `docs/reference/workflow_implementation.md`: per sub-project, the `Snakefile` path, what the
  sub-project does, and a description of every script and rule (dataset processing, brain- and
  model-space nearest neighbours, brain-model and model-model alignment, Spearman RSA, the
  additional tests and their runner, the summary-table conventions, visualisation and every
  module of `workflow/libraries/`). Method details that already had a home
  (`fmri_preprocessing.md`, `nature_stories_stimuli.md`, `model_embeddings.md`, `statistics.md`,
  `brain_regions.md`, `regional_crossover.md`, `study_overview.md`) are linked, not copied.
- Additions over the manuscript appendix it comes from: `workflow/libraries/relabelled_rsa.py`
  (the RSA helpers of the additional tests, with the 1e-5 check against the published
  coefficients); a note that `run_additional_test.sh` is listed in `.gitignore` and therefore
  absent from the published repository; a note that the comparison of the corrected Nature
  Stories story lengths with ds003020 was a one-off check, not a rule.
- `README.md`: index line for the new page. `docs/reference/study_overview.md`, section 5: row
  pointing to it, and an entry in its `## Changes`.
- No code or configuration changed.

### Context

- Request: the developer decided to remove Appendix A ("Workflow Implementation and Script
  Inventory") from the manuscript and to keep its content in the project documentation, at the
  same level of detail. No existing page held a script inventory, so a new one was created.
- Files changed: `docs/reference/workflow_implementation.md` (new), `README.md`,
  `docs/reference/study_overview.md`, `docs/AI_USAGE.md` (new rows and dates), this changelog and
  the user changelog of the day.
- Verified: every Python script, `Snakefile` and library module tracked under `workflow/` at
  commit `20d9d89` appears on the page (checked with `git ls-files`); every page it links to
  exists and holds the linked topic. The script descriptions were taken from the appendix, which
  was written from the code, and were not rechecked one by one against the code.
