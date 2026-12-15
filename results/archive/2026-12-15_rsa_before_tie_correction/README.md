# Results as they were before the RSA tie correction

> *Written with AI assistance (Claude Code). See [`docs/AI_USAGE.md`](../../../docs/AI_USAGE.md).*

Copy of every result file that was recomputed on 2026-12-15, as it was before. Kept so that the
earlier numbers can be looked up or put back.

## What is here

`results/` holds the files with the paths they had in the project:

- main run, `results/spearman_alignment_scores/` and `results/spearman_alignment_scores_language/`:
  the model-level and concept-level RSA files of `narratives` and `nature_stories`, 24 language
  models, three similarity types (576 files);
- main run, the same two folders and `results/spearman_alignment_scores_vision/`: the RSA files
  of `caption_scene` and `nsd_data` (624 files), recomputed later the same day;
- main run, `results/tsv_summaries/`: the three `all_spearman_alignment_scores` tables (whole
  brain, language, vision; all datasets) and the three `summary_spearman_alignment_scores`
  tables (the vision tables and the three `summary` tables did not change);
- main run, `results/pictures/`: the 56 RSA figures that were redrawn (26 of the story
  datasets, 30 of `caption_scene` and `nsd_data`; these 30 came out the same, byte for byte);
- the four layer-depth runs, `results/tests/layer_depth/depth_<D>/results/`: the same 576 RSA
  files and the whole `tsv_summaries/` folder of each;
- additional tests, `results/tests/`: the complete output folders of `narratives_dependencies`,
  `model_dependence` (with its `REPORT.md` of 2026-12-14), `duration_length_controls` and
  `shapes_checks`.

`SHA256SUMS` lists the checksum of every file (`sha256sum -c SHA256SUMS` from this folder).

## Where the files come from

The RSA files were written by the main run (file dates are kept: 2026-11-25 for the story
datasets) and the layer-depth runs of 2026-11-30, by rule `compute_spearman_alignment_with_empirical_p_value` and rule
`aggregate_all_spearman_alignment_scores`, with the script
`workflow/spearman_alignment/scripts/compute_spearman_alignment_with_empirical_p_value.py` as it
is in commit `992244a` (last changed in `9ac08c8`, 2026-11-20). The test outputs are of
2026-12-14. The results are not tied to a commit; the dates are the only record.

## What differs from the current files

In the RSA files and the `all_spearman_alignment_scores` tables, only two columns (rows):
`number_of_null_scores_at_least_as_large` and `empirical_upper_tail_p_value`. The old script
counted a relabelled coefficient equal to the observed one, or not, according to floating-point
rounding; the current one always counts it. Coefficients, null means and null standard deviations
are the same. At model level only Nature Stories changed (p-values up to 0.0004 higher); at
concept level most p-values of the two story datasets are higher (up to 0.016), and 105 of the
312,000 of `caption_scene` and `nsd_data` are 0.0001 higher. The test tables differ in
the p- and q-values that derive from these, and in those of the tests' own comparisons, which
were corrected in the same way. The details are in
`docs/changelog/developers/2026-12-15_bugfix_refactor_documentation.md`.

## Putting the files back

From the project root: `cp -a results/archive/2026-12-15_rsa_before_tie_correction/results/. results/`.
The files then no longer match the current script, and Snakemake does not notice (it does not
track the script of this rule).
