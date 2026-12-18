# 2026-12-18 — developer changelog

> *Written with AI assistance (Claude Code). See [`docs/AI_USAGE.md`](../../AI_USAGE.md).*

- NSD stimulus windows start 2 volumes after the onset in the main pipeline (new feature, documentation)

---

## 10:54 — NSD stimulus windows start 2 volumes after the onset in the main pipeline

Kind: new feature, documentation

- `config/config.yaml`: `nsd_data.onset_shift_volumes` is 2 (was 0). `make_nsd_manifest.py` adds it
  to the start of every window, so the 3-volume windows cover 2.7–6.7 s after the image onset
  instead of 0–4 s. No script or rule changed. Caption Scene (`onset_shift_s: 0`) is unchanged.
- What it rebuilds: the NSD manifests, `assemble_nsd_bold`, the NSD ISC and brain nearest
  neighbours (whole cortex and visual region), the NSD model–brain alignment, p-values and Spearman
  scores, then the summary tables and plots. Every NSD model–brain number changes.
- `make_nsd_manifest` also rewrites `nsd_stimulus_manifest.tsv` and `excluded_stimuli.txt`, which do
  not depend on the window. Left alone, their new modification times would rerun
  `export_nsd_stimuli`, 14 `get_embeddings` jobs and 2,730 NSD model–model jobs. For this
  change the rule was run on its own, both files were compared with copies taken before, and their
  old modification times were restored (`touch -r`).
- `hemodynamic_shift` test: no code change. Its shifts count from the main window, so its existing
  NSD tables (computed with the window at the onset) have the present main window as their shift 2,
  and a rerun would overwrite them.
- Documentation: `docs/reference/fmri_preprocessing.md` (step 2, "Limitation: the hemodynamic
  delay", with the Caption Scene results of the shift test), `docs/reference/study_overview.md`
  (sections 6 and 7), `docs/reference/workflow_implementation.md` (`make_nsd_manifest.py`),
  `docs/guides/additional_tests.md` (section 11).
- Still to do once the rerun has finished: rerun the additional tests `regional_crossover` and
  `model_dependence`, which read NSD brain results, and update the NSD numbers quoted in the
  reference pages.

### Context

- Request: implement the hemodynamic shift for NSD in the main pipeline, after the results of the
  hemodynamic shift test.
- Files changed: `config/config.yaml` and the four documentation files above.
- Verification: a dry run before the change had nothing to do; a dry run with the new value listed
  only NSD jobs and the summaries and plots that read them. `make_nsd_manifest` has been run
  with the new value (same 1,000 images and 21,118 presentations) and the modification times of the
  two unchanged files restored; a dry run then listed 1,165 jobs, with no embeddings or model–model
  jobs. The rest of the rerun is still to be done: until then the NSD results in `results/` are
  those of the window at the onset.
