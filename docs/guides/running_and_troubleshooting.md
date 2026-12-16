# Running the pipeline and troubleshooting

> *Written with AI assistance (Claude Code). See [`docs/AI_USAGE.md`](../AI_USAGE.md).*

This guide covers what you need once the pipeline is set up (see the [README](../../README.md)):
how to run parts of it, when Snakemake reruns a job, the settings that change many results, the
software environments, and what to do when a run fails. How the results are computed is described
in the [reference pages](../../README.md#documentation).

## 1. Running

From the project root, with the base environment active:

```bash
snakemake --use-conda --cores <N>
```

On node5, the usual command is `snakemake --use-conda --cores 4 --resources gpu=1`
(`resources: gpu=1` makes the embedding jobs run one at a time on the GPU).

Useful variations:

```bash
# dry run to see what would be executed
snakemake --use-conda --cores <N> -n

# list only the rules that would run, with their job counts
snakemake --use-conda --cores <N> -n --quiet rules

# build a specific target only, e.g. the brain-model summary table
snakemake --use-conda --cores <N> results/tsv_summaries/all_model_brain_alignment_scores.tsv

# preview what a config change would rebuild, without editing config.yaml;
# the rerun triggers leave out conda-env changes, so only the setting's own effect is listed
snakemake --use-conda --cores <N> -n --quiet rules \
    --rerun-triggers mtime params input code \
    --config minimum_subjects_per_stimulus=3

# run only some of the similarity metrics (here: skip Spearman) for this run,
# without editing config.yaml
snakemake --use-conda --cores <N> --config 'similarity_types=["cosine","pearson"]'

# redraw every plot after the plotting code changed (see section 2)
snakemake --use-conda --cores <N> --rerun-triggers mtime \
    --forcerun plot_brain_model_alignment_lineplot plot_concept_alignment_boxplot \
               plot_brain_model_alignment_enrichment_lineplot \
               plot_concept_alignment_enrichment_boxplot plot_spearman_alignment \
               plot_alignment_enrichment_model_size \
               plot_alignment_heatmap plot_empirical_p_value_heatmap \
               plot_similarity_comparison_alignment_lineplot \
               plot_similarity_comparison_enrichment_lineplot \
               plot_similarity_comparison_spearman_lineplot
```

A clean run of everything takes about 33 h on node5; see
[`clean_run_duration.md`](../reference/clean_run_duration.md).

**Parallelism.** No rule declares `threads:`, so Snakemake counts every job as one core and
`--cores <N>` runs up to `<N>` jobs at once. A few steps also parallelize internally, with
`number_of_workers` worker processes or threads (`config/config.yaml`, default 4): NSD's
functional-to-MNI registration (`assemble_nsd_bold`), the Caption Scene T1w-to-MNI registration
(`register_caption_scene_t1w`, one job per subject, about 3 min each) and the two summary-table
steps (`aggregate_all_p_value_outputs` and `aggregate_all_llm_llm_p_value_outputs`). Snakemake
does not reserve cores for these workers, so these steps never wait for free cores, but while one
runs alongside other jobs the run briefly uses more CPUs than `--cores`. Lower
`number_of_workers` if that is a problem.

### Additional tests

The tests outside the main pipeline, such as the layer-depth test, have their own Snakefiles in
`workflow/additional_tests/`; how to run each one is in [`additional_tests.md`](additional_tests.md).

### Checking the documentation

Some numbers in the documentation are copies of the config or of the manifests. A separate
Snakefile writes them or checks them; run it after the main pipeline, and after editing the
documentation:

```bash
snakemake -s workflow/documentation_checks/Snakefile --use-conda --cores 1 --forceall
```

`--forceall` is needed because the documentation is not an input of the rule, so an edit would
not make it run. It takes a few seconds and:

- writes `results/tsv_summaries/dataset_counts.tsv`, one row per dataset: concepts, subjects,
  presentations, subjects per concept, presentations per subject and concept, and the time points
  per concept, counted over the concepts of each dataset's `isc_inputs.tsv`;
- rewrites the two generated tables of
  [`study_overview.md`](../reference/study_overview.md): the dataset counts (section 2, with *k*
  from the config) and the models (section 3, from `config/config.yaml`). Each sits between a
  `<!-- generated: ... -->` line and `<!-- end of generated table -->`; an edit made by hand there
  is overwritten;
- checks that every row of the parameter table (section 4) that comes from the config holds its
  current values: atlas, minimum subjects, regions, text chunks, similarity types, relabellings
  and seed;
- checks that every relative link in `README.md` and in `docs/` points to an existing file
  (anchors are not checked).

It stops with the list of problems if a parameter row or a link is wrong; the regenerated tables
are written even then. Review the change with `git diff docs/reference/study_overview.md`.

### Version used for the manuscript

The results reported in the manuscript come from commit `2ad6172`
(`2ad61725bcd8e3f5b441c4181f2fdbc68becd7a5`, 1 December 2026), the commit the branch
`additional_tests` was created from. To rerun that version, check it out before running:

```bash
git checkout 2ad6172
```

## 2. When Snakemake reruns a job

Snakemake reruns a job when its inputs, params or the rule's own code change. It does not see
edits to a Python script called from `shell:`, or to a helper function defined outside a rule's
`run:` block.

**Covered by `code_version()`.** These rules have a `code` param, `code_version(...)`
(`workflow/libraries/code_version.py`), that holds a hash of their helper functions, or of their
script and the `workflow/libraries/` modules it imports. Editing that code reruns the rule and
everything downstream of it. For helper functions only the compiled code counts (comments and blank
lines do not); scripts and the libraries they import are hashed byte for byte, so even a comment or
the AI-attribution header line of `make_nsd_manifest.py` or `make_caption_scene_manifest.py` reruns
its whole dataset:

- the dataset manifests: `make_nsd_manifest`, `make_caption_scene_manifest`,
  `write_narratives_parcel_manifest`, `write_narratives_isc_manifest`,
  `write_nature_stories_parcel_manifest`, `write_nature_stories_isc_manifest`,
  `write_nsd_parcel_manifest`, `write_nsd_isc_manifest`;
- the summary tables: `aggregate_all_p_value_outputs`, `aggregate_all_llm_llm_p_value_outputs`,
  `aggregate_all_spearman_alignment_scores`, `summarise_alignment_scores`,
  `summarise_regional_alignment`.

The `write_*_manifest` rules also have a `data` param listing the values their helpers read
(for example `NARRATIVES_TASK_GROUPS`, built from the `narratives:` config section,
`minimum_subjects_per_stimulus` and `scan_exclude.json`), so they rerun when the manifest's content
would change, whatever the cause. When a helper starts reading a new module-level variable, add it
to the rule's `data` list.

This relies on the `params` rerun trigger, so a run with `--rerun-triggers mtime` misses such
edits.

**The `get_embeddings` command text.** Snakemake also reruns a job when the `shell:` text of
its rule changes. `--relative_depth` is written in that text as `{params.relative_depth_arg}`,
which is empty when `relative_depth` is null (the main pipeline) and `--relative_depth <f>` when a
run sets it (the layer-depth test); changing `relative_depth` reruns the embeddings through the
`params` trigger, not through the text.

**Not covered.** For every other rule, force the rerun yourself with `--forcerun <rule>` after
changing its code. This includes:

- the plots (see the command in section 1);
- the embedding and ISC code, including the shared `libraries/` modules, for example
  `--forcerun get_embeddings compute_narratives_isc compute_nature_stories_isc`;
- `create_isc_manifest`, `write_narratives_problematic_stimuli` and
  `write_nature_stories_excluded_stimuli` (the last two write the excluded-stimuli lists);
- the model-side similarity code (`workflow/libraries/compute_similarity.py`,
  `compute_relabelled_alignment.py` and the scripts that use them):
  `--forcerun compute_llm_nearest_neighbours compute_spearman_alignment_with_empirical_p_value
  relabel_llm_similarity_and_compute_relabelled_llm_alignment_score
  relabel_llm_similarity_and_compute_relabelled_llm_llm_alignment_score`, which reruns every
  brain-model and model-model result.

## 3. Settings that change many results

**`similarity_types`** lists the similarity metrics: `cosine` (angle between two vectors),
`pearson` (linear correlation of their values) and `spearman` (correlation of the ranks of their
values, so only the order counts). Only these three are accepted. Every analysis and plot is
produced once per listed metric. The nearest-neighbour rules (`compute_llm_nearest_neighbours`,
`compute_isc_nearest_neighbours`) always write the files of all three metrics, whatever the list
says, so changing it never reruns them: removing a metric drops its alignment, Spearman and plot
jobs, and adding one back runs only those jobs, from the neighbour files already on disk.

**`minimum_subjects_per_stimulus`** (default 2) keeps a stimulus only if at least that many
different subjects saw it. It must be at least 2 (ISC needs two observations) and at most 8 (the
number of subjects in `caption_scene` and `nsd_data`). In `narratives` it drops a story only from
15 upwards, and `nature_stories` ignores it (it requires every subject for every story). Changing it
rebuilds that dataset's brain inputs *and* its model embeddings; preview the effect with the
`--config` dry run of section 1. With the default, `nsd_data` and `caption_scene` keep about 1,000
stimuli each, so their `number_of_neighbours` values must stay below that.

**`max_chunk_length`** sets the chunk length, in tokens, for every language model. Its value
decides whether `get_embeddings` passes `--chunk_max_length` to `get_embeddings.py` at all:

| `max_chunk_length` | What `get_embeddings.py` receives | Chunk length used |
|---|---|---|
| an integer, e.g. `2048` (default) | `--chunk_max_length 2048` | exactly that value, for **every** language model |
| `null`, `"none"`, `"null"`, `""`, or the key left out | **no** `--chunk_max_length` argument | inferred per model by `get_safe_max_length()`: the smallest of the tokenizer's `model_max_length`, the config's `max_position_embeddings` and its `text_config.max_position_embeddings`, ignoring values of 100,000 or more and falling back to 2048 when none are left |

> **Watch out:** with `null`/`"none"`, the chunk length is **not the same across models**. Gemma
> 1/2 get 8192 (their `max_position_embeddings`), Gemma 3 270M/1B and Gemma 3n 32768, OpenLLaMA
> 2048 (its own limit), and BLOOM, Gemma 3 4B/12B/27B and Gemma 4 fall back to 2048 (BLOOM
> declares no context length; the Gemma ones declare 131,072 or more). Since chunk length changes the
> embeddings, models are then compared under different conditions. Longer chunks also need much
> more GPU memory (see section 6). Use `null` only if you want each model's native context on
> purpose.

Vision models never receive `--chunk_max_length`, because images are not chunked. The value is
recorded per stimulus in the `chunk_max_length` column of each embeddings file. Changing it reruns
every language model's `get_embeddings` job and everything downstream. How the chunks are embedded
is described in [`model_embeddings.md`](../reference/model_embeddings.md).

**`atlas: regions`** lists, per stimulus type, the Schaefer parcels of the language and visual
regions. Each key adds a full set of brain-model results with the suffix `_{key}` (for example
`results/alignment_scores_language/`), computed from `results/{key}_mind/`. Changing a list reruns
only that region's chain, from `extract_region_isc_dataframe` on (its `region_parcels` param
changes); the whole-cortex results are not affected. To build one region only, request its summary
tables, for example `results/tsv_summaries/all_model_brain_alignment_scores_language.tsv` and
`results/tsv_summaries/all_spearman_alignment_scores_language.tsv`. The regions and their parcels are described
in [`brain_regions.md`](../reference/brain_regions.md).

**Adding a model.** Add its block under `models:` in `config/config.yaml` and rerun the pipeline.
Snakemake runs only the jobs that involve the new model (its embeddings, its alignment with the
brain and with every other model), then rebuilds the summary tables and plots. Before adding one,
check the two limitations of section 5.

## 4. Software environments

Every rule that runs a Python script declares its own `conda:` environment
(`workflow/*/envs/*.yaml`), which Snakemake creates automatically with `--use-conda`. The other
rules run in the base environment: the `run:` rules, which write the manifests and the
excluded-stimuli lists (`write_*_manifest`, `write_narratives_problematic_stimuli`,
`write_nature_stories_excluded_stimuli`) and check the Nature Stories stimuli
(`verify_nature_stories_stimuli`); `fetch_mni_template` (`curl`) and
`rename_narratives_stimuli_transcipts` (`cp`); and the rules that only touch a flag file
(`mark_*_isc_done`, `finish_caption_scene_isc`, `extract_caption_scene_parcels`). Anything the
`run:` rules and the Snakefiles import comes from the base environment, for example pandas 2.x
instead of the pandas 3 of the rule environments. Every package listed in an environment file is pinned
to an exact version (`- numpy=2.5.3`; pip packages as `netneurotools==0.3.0`, and `nsdcode` at a
fixed git commit), so a rebuilt environment gets the same versions. Packages that are not listed
(dependencies of dependencies) are not pinned and can still move. The versions were chosen on
2026-10-01 as the latest release of each package, with Python 3.14.7 in every environment. The
base environment pins `snakemake=9.27.0`, which requires `pandas <3`, so it has pandas 2.x while
the rule environments use pandas 3. `llm_nearest_neighbours` also lists `cuda-cudart-dev`: it
provides `cuda.h`, which triton needs to compile a small CUDA helper the first time PyTorch runs a
triton kernel on the GPU (the Gemma models do). Without it, a freshly built environment crashes
there.

To upgrade a package:

1. Find the latest version on the environment's channels, e.g.
   `mamba search -c conda-forge <package>` (`-c bioconda` for snakemake).
2. For a new major or minor release, read its release notes and search the code for the APIs it
   changes.
3. Edit the pin. If another package caps it (e.g. `pandas <3`), use the highest version the cap
   allows, and write the cap in a comment next to the pin.
4. Changing an environment file makes Snakemake rebuild that environment and rerun every job that
   uses it. Before that, run one representative job in the new environment and compare its
   outputs with the current results.

**Removing old environments.** Every edit of an environment file creates a new environment under
`.snakemake/conda/` (a folder named after a hash, plus a `.yaml` and a `.env_setup_done` file of
the same name) and leaves the old one on disk. To remove the old ones:

1. List the environments in use: `snakemake --list-conda-envs` (third column, `location`).
2. Delete every other hash-named folder in `.snakemake/conda/`, with its `.yaml` and
   `.env_setup_done` files, naming each one explicitly.

Do not use `snakemake --conda-cleanup-envs` for this: its help text says it removes unused
environments, but in Snakemake 9.27 it deletes the environments the workflow **uses** and keeps
the old ones. If that happens, rebuild them without running any job:

```bash
CONDA_OVERRIDE_CUDA=12.9 snakemake --use-conda --conda-create-envs-only --cores 1
```

`CONDA_OVERRIDE_CUDA=12.9` matters on a machine without a GPU, such as the frontend: without it
conda installs the CPU build of PyTorch in `llm_nearest_neighbours` (no triton, no GPU), under the
same environment folder, so Snakemake does not notice. Check with
`.snakemake/conda/<hash>_/bin/python -c 'import torch; print(torch.version.cuda)'`, which must
print `12.9`.

## 5. Model limitations

**Multimodal models are not supported.** Gemma 3n and Gemma 4 can read images, but their
processor requires a text prompt with an image placeholder token, and the pipeline passes images
alone. They are therefore configured as `modality: "language"` and embedded from text only.

**Mixture-of-experts (MoE) models do not fit on node5's 24 GB GPU.** In Transformers, their
experts are stored as fused `nn.Parameter` tensors rather than `nn.Linear` layers, and
bitsandbytes quantizes only `nn.Linear`, so the experts stay in bf16 whatever
`quantization_method` says. Gemma 4 26B A4B (`gemma4_26ba4b`) is commented out in
`config/config.yaml` for this reason: about 22.8B of its 25B parameters are experts (~46 GB in
bf16). Before adding a model, check its `config.json` for `num_experts`, `num_local_experts` or
`enable_moe_block`.

## 6. Troubleshooting

- **The pipeline stops at once with `ValueError: config: ...`**: the main config values (model
  modality, quantization, model-key format `<family>_<size>`, similarity types,
  `minimum_subjects_per_stimulus`, `relative_depth`, neighbourhood sizes) are checked when the
  pipeline starts, before any job runs. The message names the key and the accepted values; fix
  the value in `config/config.yaml`.
- **`ProtectedOutputException` / write-protected files under `resources/models/`**: pretrained
  models are downloaded via `huggingface_hub`, which can leave downloaded files (and sometimes
  their directory) read-only. Run `chmod -R u+w resources/models/` and retry. If Snakemake also
  reports that a model's software environment definition has changed since it was downloaded,
  either launch with `--rerun-triggers mtime` to ignore that check, or run
  `snakemake --cleanup-metadata <path>` for the affected outputs if you're confident the
  downloaded weights don't need re-fetching.
- **A rule fails because a manifest has an old layout** (for example
  `Manifest is missing columns: ['subject']`): the manifest was written by an older version of
  the code and was not rebuilt. This happens after a run with `--rerun-triggers mtime`, or for a
  rule not covered by `code_version()` (section 2). Force it with `--forcerun <rule name>`.
- **Results don't change after editing a dataset's inclusion rules**: the manifest rules rerun
  by themselves when their code or the data they are written from changes (section 2), but the
  excluded-stimuli rules of Narratives and Nature Stories do not. Force them, e.g.
  `--forcerun write_narratives_problematic_stimuli`. If
  `create_isc_manifest` stops with `FileNotFoundError: N of M eligible stimuli have no ISC file`,
  the dataset's `excluded_stimuli` file is older than its ISC outputs; the same forced rerun fixes
  it.
- **A rule fails with `exit status 126` and `message: None`**: usually the command line was longer
  than Linux allows (`getconf ARG_MAX`, 2 MB on frontend and node5), so the program never started
  ("Argument list too long"). This happens when a rule passes thousands of input paths. Pass them
  through an argument file instead, as `aggregate_all_llm_llm_p_value_outputs` does: write them
  one per line with the `printf '%s\n'` builtin, call the script with `@file`, and give its
  `argparse.ArgumentParser` `fromfile_prefix_chars = "@"`.
- **A rule fails with only `CalledProcessError … returned non-zero exit status 1`**: the Snakemake
  log doesn't include the script's own error message. Copy the rule's `shell:` command from the
  log and re-run it inside the conda env the log names:
  `source "$(conda info --base)/bin/activate" .snakemake/conda/<hash>_` (the conda that built
  the environments, as in `.envrc`), then
  `export PYTHONPATH="$PWD/workflow:$PYTHONPATH"`. That prints the full Python traceback. For a
  quicker test, lower `--number_of_relabellings` and point the output at a scratch path. After
  fixing the problem, restart with `--rerun-incomplete`, so that the half-written outputs left by
  the crash are rebuilt. Unpinned dependencies (section 4) can still change when an environment
  is rebuilt and break code that used to work.
- **`get_embeddings` crashes on a large language model (GPU out of memory)**: the attention memory
  grows with the square of the chunk length. With 8192-token chunks, gemma2_27b (4-bit) needs more
  than the 24 GB of node5's GPU: Gemma 2 must use eager attention, and one fp32 attention matrix
  is about 8.6 GB per layer. Keep `max_chunk_length` at 2048 (section 3). Don't switch such a
  model from 4-bit to 8-bit: that shrinks only the weights, and 27B parameters at 8-bit (~27 GB)
  don't fit on the GPU at all. If loading fails with `ValueError: Some modules are dispatched on
  the CPU or the disk`, the quantized model doesn't fit even before any text is read; for MoE
  models this is expected (section 5).
- **A job wrote its complete output but its process never exits** (0 CPU time for hours, main
  thread blocked in `futex`): such a job holds one of the `--cores` slots, and enough of them stop
  the run. Reading parquet files with `pd.read_parquet` on a local path used to cause this: pandas
  opened a Python file object, and closing it on a pyarrow I/O thread after Python had shut down
  deadlocked the exit. Scripts therefore read parquet files with `read_parquet()` from
  `workflow/libraries/parquet_io.py`, which lets pyarrow open the file itself; use it in new
  scripts too. If a job still hangs, record every thread's stack on node5 before ending it
  (`gdb -p <pid> -batch -ex "thread apply all bt"`). Then end it with exit status 0, so that
  Snakemake keeps the output and the run goes on: `gdb -p <pid> -batch -ex "call (void)_exit(0)"`.
  A plain `kill` makes Snakemake count the job as failed, and without `--keep-going` it then
  schedules no new jobs.
- **"Requested k neighbours, but only n candidates"**: a dataset's `number_of_neighbours` must be
  smaller than its number of included stimuli (about 1,000 for `nsd_data` and `caption_scene`).

### Archived results

`results/archive/` is where results that a correction replaces are kept, one folder per
correction, named with the date and the reason. Inside, a `README.md` says what the files are and how to put them
back, `SHA256SUMS` lists their checksums, and `results/` holds the files with the paths they had
in the project. No rule reads or writes this folder. Like the rest of `results/`, the archived
files are not tracked in git; only Markdown files are (`.gitignore` lets `*.md` under `results/`
through), so each archive's `README.md` is versioned.

No archive is kept at present. The RSA results from before the tie correction
(`docs/reference/statistics.md`, section 6) differed from the current ones only in p-values,
q-values and tie counts, with no count of significant results changed, and were deleted. They
can be rebuilt by running the RSA script of commit `992244a` (relabellings use the configured
`random_seed`, so the output is the same).

The RSA rule (`compute_spearman_alignment_with_empirical_p_value`) does not track its script, so
after a change of that script its jobs must be forced: name the output files to recompute and
add `-f`, or use `--forcerun` with the rule's name to recompute all of them. The 312 jobs of
Caption Scene and NSD are the long ones: about 6 minutes each on one thread, half an hour in
all with `--cores 64`; the 288 jobs of the two story datasets take under 2 minutes together.
Set `OMP_NUM_THREADS=1` before starting Snakemake: a job with 8 threads takes almost twice as
long as with one and keeps several processors busy, with the same output.

### Leftover outputs from older versions

**Model-side results computed without the cap.** Model nearest neighbours, relabelled scores,
Spearman RSA results and every summary table built from them that were computed before model
vectors were capped (`docs/reference/model_embeddings.md`, section 5) are uncapped, and Snakemake
does not rerun them by itself. Rerun them with the `--forcerun` command for the model-side
similarity code in section 2; until then, do not mix them with newly computed results.

Results directories written by older versions of the pipeline can contain files that the current
code no longer produces or reads. They are safe to delete:

- `*_similarity.parquet` files, and neighbour files with a `_<k>NN` suffix (the pipeline no
  longer writes full stimulus × stimulus similarity matrices);
- `results/mind/nsd_data/single_stimulus_bold_mni/` (full-brain MNI volumes per NSD
  presentation);
- `results/mind/caption_scene/intermediate_files/single_stimulus_bold/` (about 121 GB of cropped
  Caption Scene volumes, now warped and cut in memory) and the old copy of
  `csd_events_manifest.tsv` in `results/mind/caption_scene/intermediate_files/manifest/` (the
  manifest now lives in `results/mind/caption_scene/manifests/`);
- plot folders directly under `results/` (for example `results/alignment_heatmaps/`): plots now
  live in `results/pictures/`. Move them there to keep the plots without redrawing them, or delete
  them;
- `results/spearman_alignment/`: the Spearman tables now sit in
  `results/spearman_alignment_scores/` and the plots in `results/pictures/`;
- NSD parcel files without a repetition in their name
  (`results/mind/nsd_data/parcels/task-*/sub-<NN>_task-*_parcel_ts.npy`): the current files are
  named `sub-<NN>_rep-<NN>_task-*_parcel_ts.npy`;
- Caption Scene parcel files with unpadded numbers
  (`results/mind/caption_scene/parcels/task-*/sub-1_ses-13_run-50_*_parcel_ts.npy`): the current
  files are named `sub-01_ses-13_run-050_*_parcel_ts.npy`, as in `csd_events_manifest.tsv`;
- `isc_reliability.tsv` in each `results/mind/<dataset>/` folder and
  `results/mind/all_isc_reliability.tsv` (the ISC reliability is no longer computed), and
  `results/mind/caption_scene/manifests/isc_manifest.tsv` (written only for that analysis);
- `results/mind/narratives/qc/task-*_length_check.json` (the length checks are no longer
  written as files);
- `results/mind/nature_stories/qc/valid_voxel_counts.tsv` (the per-subject voxel counts are
  only printed now);
- `results/tests/layer_depth_pilot_100/` (the layer-depth test no longer runs the last layer,
  whose results are the main ones);
- `results/tests/layer_depth_pilot_<D>/` and `results/tests/layer_depth_<D>/` for the other
  depths, and `results/tests/layer_depth_model_size_within_family_spearman.tsv`: the layer-depth
  test now writes to `results/tests/layer_depth/depth_<D>/` and
  `results/tests/layer_depth/model_size_within_family_spearman.tsv`. To keep their results, move
  them there (`mv`) and add one `../` to each link inside a depth directory (`config`,
  `resources`, `workflow` and the links in `results/mind/` and `results/language_mind/`): the test
  recreates the links only when a depth's summary table is missing;
- in `.snakemake/metadata/` and `.snakemake/incomplete/`, the records of files that no longer
  exist (each file name is the base64-encoded path of an output). Snakemake reads a record only
  when its file exists, so removing them changes nothing.

If `plot_spearman_alignment` stops with a missing
`empirical_null_standard_deviation_spearman_coefficient` column, the model-level Spearman TSVs
predate that column. Rebuild them once with
`--forcerun compute_spearman_alignment_with_empirical_p_value`.

## Changes

### 2026-10-06 16:30 — guide created

Created from the "Running the pipeline", "Setup → Pinned versions", "Models" and
"Troubleshooting" parts of `README.md`, when the README was cut down to an overview. Corrected on
the way: the troubleshooting entries still said that the manifest rules don't rerun when their
code changes, which has not been true since the `code_version()` rerun trigger of 2026-10-05; the
list of rules it covers and does not cover is now in section 2. The stale-output notes were
gathered under "Leftover outputs from older versions", without their dates.

### 2026-10-07 09:10 — clean-run duration updated

The clean-run duration quoted in section 1 went from about 29 h to about 32 h, after the node5
runs of 2026-10-05 and 2026-10-06 measured the Caption Scene per-run extraction.

### 2026-10-07 13:55 — warning about `--conda-cleanup-envs`

Section 4 now warns against `snakemake --conda-cleanup-envs`, which in Snakemake 9.27 deletes the
environments in use instead of the unused ones (it did so on 2026-10-07).

### 2026-10-07 14:45 — how to remove old environments

Section 4 now describes how to remove old environments by hand, and how to rebuild the ones in
use (with `CONDA_OVERRIDE_CUDA=12.9`, without which a rebuild on the frontend got the CPU build of
PyTorch); it replaces the warning added earlier the same day.

### 2026-10-08 09:43 — ISC reliability rules removed; script hashes include comments

`write_caption_scene_isc_manifest` and `aggregate_isc_reliability` were removed from the
`code_version()` lists with the ISC reliability. The section also said that comments and blank
lines never count; that holds for helper functions only, not for hashed scripts, as an edit to
`make_caption_scene_manifest.py` showed (it would have rerun the whole Caption Scene chain).

### 2026-10-08 09:45 — manifest rules rerun when their data changes

The `write_*_manifest` rules got a `data` param, so a change of the config values or files they
are written from now rebuilds them. The "not covered" item about that data and the troubleshooting
entry about `MissingOutputException` after lowering `minimum_subjects_per_stimulus` were removed,
and the inclusion-rules entry now forces only the excluded-stimuli rules. The clean-run duration in section 1 went from about 32 h to about 31 h, after
`caption_scene` and `nsd_data` went from four neighbourhood sizes to three.

### 2026-10-09 09:40 — jobs that hang after writing their output

New troubleshooting entry. A hang in the run of 2026-10-08 was traced with gdb to
`pd.read_parquet` on a local path (a deadlock between pyarrow 25 and Python 3.14 at interpreter
exit); the hangs of the 2026-09-30 and 2026-10-05 runs showed the same symptoms. All scripts now
read parquet files through `read_parquet()`.

### 2026-10-09 15:14 — similarity-comparison plots added to the redraw command

The command that redraws every plot now also forces the three rules of the new
similarity-comparison line plots.

### 2026-10-12 09:51 — corrections from a check against the code

- Section 3: with `max_chunk_length: null`, Gemma 3 270M/1B and Gemma 3n would get 32768 tokens,
  not 2048 as stated; the table now also names `text_config.max_position_embeddings`, which
  `get_safe_max_length()` reads.
- Section 1: the Caption Scene T1w registration takes about 3 min per subject (measured median
  3.2 min), not about 2 min.
- Section 6: the environments are activated with the `activate` of `conda info --base`, as in
  `.envrc`, instead of a fixed `/opt/conda/miniconda3` path, which is not the conda that builds
  them.

### 2026-10-12 10:05 — rules without their own environment; `similarity_types` reruns

- Section 4 said that every rule declares its own `conda:` environment. Fifteen rules do not and
  run in the base environment (the `run:` rules, two shell rules and the flag rules); they are now
  listed.
- Section 3 said that adding a similarity metric reruns the nearest-neighbour rules and rewrites
  every metric's files. Both rules always write all three metrics' files, independently of
  `similarity_types`, so changing the list only adds or drops the downstream jobs of that metric.
  The job count quoted for adding `spearman` described the older design and was removed.

### 2026-10-14 15:15 — more leftover outputs listed

"Leftover outputs from older versions" now also lists the NSD parcel files without a repetition
in their name, the ISC reliability tables and the Caption Scene `isc_manifest.tsv`, the Narratives
length-check JSON files, and stale Snakemake records. All of them were found in this copy of the
project with `snakemake --list-untracked` and by decoding the `.snakemake/` records, checked
against the code, and deleted; a dry run afterwards planned no job.

### 2026-10-14 15:35 — region setting

Section 3 now describes `atlas: regions`, added on this day: what each key produces, what a change
reruns, and how to build one region only.

### 2026-10-14 17:45 — summary tables moved to `results/tsv_summaries/`

The summary tables (`all_*.tsv`) are now written to `results/tsv_summaries/` instead of
`results/`; the paths on this page were updated.

### 2026-10-14 18:20 — Nature Stories voxel-count table added to the leftovers

`results/mind/nature_stories/qc/valid_voxel_counts.tsv` is no longer written, because nothing
used it, and is now listed under "Leftover outputs from older versions".

### 2026-10-22 18:05 — clean-run duration and Spearman rule name updated

The clean-run duration in section 1 went from about 31 h to about 33 h, now that the estimate
counts the jobs of the region analyses. The rebuild command under "Leftover outputs from older
versions" named the Spearman rule by its old name, `compute_spearman_alignmentwith_empirical_p_value`,
which no longer exists; it now uses `compute_spearman_alignment_with_empirical_p_value`.

### 2026-10-27 11:09 — Caption Scene parcel files with unpadded numbers listed

"Leftover outputs from older versions" now lists the Caption Scene parcel files named with
unpadded subject, session and run numbers. 15,900 of them, written on 2026-09-24, were found next
to the 15,900 files the manifest uses, checked against `csd_events_manifest.tsv`, and deleted.

### 2026-11-13 18:00 — layer-depth pilot and the `get_embeddings` command text

Section 1 now explains how to set up and run the layer-depth pilot (BLOOMZ at 75% depth on
Narratives, in its own working directory). Section 2 explains why the new `--relative_depth`
option sits after the end of the `get_embeddings` command text.

### 2026-11-16 15:42 — configuration checks described

Section 6 now describes the configuration checks made at startup and the error they raise. This
was a sentence in the README, which now links here.

### 2026-11-19 10:00 — layer-depth pilot extended to Gemma and to four depths

Section 1 now describes the pilot as it is run: the 16 enabled Gemma models were added to the
five BLOOMZ models in `config/layer_depth_pilot.yaml`, at the developer's request, and the pilot
runs at 25%, 50%, 67% and 75% depth, one working directory per depth under `results/tests/`,
launched one after the other. The section described a single 75% run in
`results/layer_depth_pilot/`, which has been removed. Added a warning that quantised models and
Gemma 3n have not been checked at intermediate depths.

### 2026-11-19 11:10 — Gemma 3n left out of the layer-depth pilot

The first Gemma run of the pilot stopped at 25% depth because `get_embeddings` cannot pool Gemma
3n's intermediate hidden states, which carry four parallel copies. Section 1 now says that the
two Gemma 3n models are left out of the pilot (14 Gemma models instead of 16), quotes the error,
and keeps the warning for quantised models only.

### 2026-11-20 12:15 — pilot with normalised depths and Gemma 3n, cap of model values

Section 1: the pilot again covers the 16 Gemma models (Gemma 3n can now be read at intermediate
depths), the overlay no longer holds `relative_depth`, and a paragraph explains how to recompute
a pilot directory after a change to `get_embeddings.py` (`--forcerun get_embeddings`), which
replaces the note on the Gemma 3n failure. Section 2 lists the `--forcerun` command for the
model-side similarity code, where the cap of model values was added. "Leftover outputs from older
versions" warns that model-side results computed before the cap are uncapped.

### 2026-11-23 10:00 — pilot covers five depths and two datasets

Section 1: the layer-depth pilot now runs at 25%, 50%, 67%, 75% and 100% depth on Narratives and
Nature Stories, as `config/layer_depth_pilot.yaml` already did;
the setup commands copy the brain results of both datasets, and the expected job list and run
time are given. The warning about quantised models is replaced by the check that the 100% pilot
embeddings equal the main ones for every model.

### 2026-11-23 16:30 — pilot run by its own Snakefile

Section 1: the pilot is now run by `workflow/layer_depth_pilot/Snakefile`, one job per depth,
instead of directories set up by hand and run one after the other. The section
describes the command, the depth list in `config/layer_depth_pilot.yaml`, the links to the main
brain results (which replace the copies), the `--allowed-rules` safeguard, the outputs and how to
rerun; the hand-made setup commands and the per-depth dry-run check are gone.

### 2026-11-25 15:15 — pilot job count and run time from the first Snakefile run

Section 1: a full depth is 1348 jobs, not 1352, and takes 1 h 10 min to 1 h 25 min (about
6 h 30 min for the five depths), as measured on the first full run of the pilot Snakefile on
node5 (2026-11-23). The four jobs fewer are the Nature Stories ISC jobs that the earlier copies
of the brain results rebuilt; with links and `--allowed-rules` no brain-side job runs.

### 2026-11-25 16:30 — depth flag written in the `get_embeddings` command

Section 2: `--relative_depth` is now a parameter written among the other options of the
`get_embeddings` command, empty when `relative_depth` is null, instead of text appended after the
command to keep the rule's text unchanged. The change makes the next run rerun every embedding
once, and everything downstream.

### 2026-11-25 17:30 — layer-depth pilot moved to the additional-tests guide

Section 1: the layer-depth pilot section moved to the new guide
[`additional_tests.md`](additional_tests.md), which says how to run every test outside the main
pipeline; its Snakefile moved to `workflow/additional_tests/layer_depth_pilot/`. A short
"Additional tests" section links to it.

### 2026-11-26 16:40 — pilot directory at 100% depth listed as leftover

"Leftover outputs from older versions" now lists `results/tests/layer_depth_pilot_100/`, since
the layer-depth pilot no longer runs the last layer.

### 2026-11-26 17:30 — concept boxplot rules renamed; model-size plots

The command that redraws every plot uses the renamed rules `plot_concept_alignment_boxplot` and
`plot_concept_alignment_enrichment_boxplot` and includes the new `plot_alignment_enrichment_model_size`.
The old `*_scatterplots*` plot folders were deleted from `results/pictures/` the same day, so they
are not listed under "Leftover outputs from older versions".

### 2026-11-27 13:40 — layer-depth test

The layer-depth pilot is called the layer-depth test (sections 1 and 2 and the leftover outputs); its file and directory names are unchanged.

### 2026-11-27 15:25 — old layer-depth directory names listed as leftover

"Leftover outputs from older versions" now lists `results/tests/layer_depth_pilot_<D>/`, since the
layer-depth test writes to `results/tests/layer_depth_<D>/`, and says how to keep their results.

### 2026-12-02 18:30 — version used for the manuscript

Section 1 now names the commit that produced the manuscript's results (`2ad6172`), so that the code
behind the reported numbers can be found even after later changes.

### 2026-12-10 17:00 — Changes entries in date order

The entries of 2026-11-26 16:40 and 17:30 were in the wrong order; they are now oldest first. No
other change.

### 2026-12-10 17:10 — layer-depth results in one folder

"Leftover outputs from older versions": the old layer-depth directories and the combined table
directly in `results/tests/` are listed, with how to move them into `results/tests/layer_depth/`.

### 2026-12-14 19:05 — rules that track their code

Section 2: `summarise_alignment_scores` added to the rules whose `code` parameter reruns them
when their script or a library it imports changes; the rule had the parameter but was not listed.

### 2026-12-15 06:30 — archived results

Section 6: new subsection "Archived results" on `results/archive/`, created
when the RSA test of Narratives and Nature Stories was recomputed after the tie correction, and
on forcing the RSA rule, which does not track its script.

### 2026-12-15 07:35 — archive covers Caption Scene and NSD; timing of the RSA rule

Section 6, "Archived results": the archive of the tie correction now also holds the RSA files of
Caption Scene and NSD, which were recomputed after the story datasets. The note on forcing the
RSA rule gives the measured running time and the advice to run its jobs on one thread each, in
place of the earlier estimate of 12 CPU-hours.

### 2026-12-15 09:15 — Markdown files under `results/` are tracked in git

Section 6, "Archived results": `.gitignore` now ignores everything under `results/` except
Markdown files, so that written documents kept next to the results they describe (the report of
the model-dependence test, the `README.md` of an archive) are versioned with the project.

### 2026-12-15 09:50 — what the RSA archive is still needed for

Section 6, "Archived results": the entry of the RSA archive now says that its files differ from
the current ones only in p-values, q-values and tie counts, with no count of significant results
changed, so it serves only to look up earlier p-values.

### 2026-12-15 10:00 — RSA archive deleted

Section 6, "Archived results": the archive `results/archive/2026-12-15_rsa_before_tie_correction/`
was deleted after the check of 09:50 showed that no count of significant results depends on it.
The section keeps the convention for future archives, states that none is kept at present, and
says how to rebuild the old RSA results.

### 2026-12-15 10:08 — no written test reports under `results/`

Section 6, "Archived results": the written report of the model-dependence test was deleted, so
the sentence on which Markdown files under `results/` are versioned now names only an
archive's `README.md`.

### 2026-12-15 14:30 — documentation check

New subsection "Checking the documentation" in section 1: the Snakefile
`workflow/documentation_checks/Snakefile`, which writes the dataset counts, regenerates the
dataset-count and model tables of the study overview, and checks its parameter table and every
relative link of the documentation.

### 2026-12-16 18:15 — `summarise_regional_alignment`

Section 2: the new rule `summarise_regional_alignment` added to the rules whose `code` parameter
reruns them when their script changes.
