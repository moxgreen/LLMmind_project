# fMRI preprocessing: what the dataset authors did, and what this workflow does

> *Written with AI assistance (Claude Code). See [`docs/AI_USAGE.md`](../AI_USAGE.md).*

This page describes, for each of the four fMRI datasets, how the BOLD data were processed
**before** this workflow receives them, and the few steps the workflow **itself** applies before
computing the brain representations (the per-stimulus, 200-parcel ISC vectors). Use it as the
source for the methods section.

## 1. Preprocessing by the dataset authors

| | Narratives | Caption Scene (CSD) | Nature Stories | NSD |
|---|---|---|---|---|
| Files used | `derivatives/afni-smooth/sub-*/func/*_space-MNI152NLin2009cAsym_res-native_desc-clean_bold.nii.gz` | `V1/derivatives/pp_data/sub-*/func/*_task-CSD_run-*.nii.gz` | `responses/S*_BOLD.hdf` (`zRresp`, `zPresp`) | `nsddata_timeseries/ppdata/subj*/func1pt8mm/timeseries/*.nii.gz` |
| Space | MNI152NLin2009cAsym (`sform_code` 3) | **each subject's native anatomical space** (`sform_code` 1, 2.5 mm) | native cortical voxels (pycortex mask) | native functional space, 1.8 mm (`sform_code` 1) |
| TR | 1.5 s; 1.52 s for the 17 `milkywaysynonyms` scans | 2.0 s | 2.0 s | 1.333 s (temporally resampled) |
| Motion / distortion / slice timing | fMRIPrep: realignment, susceptibility distortion correction, normalisation | FSL: slice timing, `topup` distortion correction, rigid motion correction, BBR alignment to the subject's anatomy, one-step resampling | done upstream (not detailed in the dataset README) | one temporal resampling (slice timing) and one spatial resampling (motion, EPI distortion, gradient non-linearity) |
| Spatial smoothing | 6 mm FWHM (AFNI `3dBlurToFWHM`, `desc-sm6`) | none described | none described | none |
| Confound regression | AFNI `3dTproject`: 6 motion parameters, first 5 aCompCor components (CSF + WM), cosine high-pass basis (128 s) | none described | none described | none |
| Detrending | **yes**: `3dTproject -polort 2` (polynomial trends up to 2nd order), output `desc-clean` | none described | **yes** (README: "detrended") | none described. Values are raw scanner units (`int16`, in-brain mean ≈ 600). The in-brain mean drifts by ~0.07 % over one run (checked on subj01, session 4, run 6). |
| Z-scoring / scaling | none (`3dTproject` run without `-norm`) | none described | **yes**: z-scored per story and voxel along time, after trimming 10 TRs at each end | none |

Sources:

- Narratives: Nastase et al., *Sci. Data* 8, 250 (2021), and the authors' code
  (`code/run_regression.py`, `code/run_smoothing.py`, `code/slurm_smoothing.sh` in
  <https://github.com/snastase/narratives>).
- Caption Scene: "A large-scale fMRI dataset for vision-language semantic association",
  *Sci. Data* (2026), doi:10.1038/s41597-026-07248-6. Trial: caption 3 s, blank 3 s, image 3 s,
  fixation 3 s; 12 s in total; 8 subjects.
- Nature Stories: the dataset's `README.md`, section "Preprocessing".
- NSD: Allen et al., *Nat. Neurosci.* 25, 116–126 (2022), and the NSD Data Manual. The file
  properties were read from the released files.

The Caption Scene space was also checked on the local files. The rows of section 2 come from the
code: `make_caption_scene_manifest.py`, `make_nsd_manifest.py`, `assemble_nsd_bold.py`,
`extract_*_parcels.py`, `libraries/fmri_processing.py`, the dataset Snakefiles and
`config/config.yaml`. **Not read verbatim:** the Narratives confound list (six head-motion
parameters, the first five principal components of eroded CSF and white-matter masks, cosine
high-pass basis with a 128 s cutoff, all in one regression model). Two automated summaries of the
paper (Nastase et al. 2021, doi:10.1038/s41597-021-01033-3, section on the AFNI workflows) agree on
it, the second on 2026-11-25, but the methods text itself could not be fetched; check it against
the paper before citing. The `-polort 2` detrending and the 6 mm smoothing were read directly from
the authors' scripts.

## 2. What this workflow does

The workflow adds **no** detrending, filtering, confound regression, smoothing or z-scoring. Its
steps are listed below.

**1. Stimulus selection.** A stimulus is kept only if at least `minimum_subjects_per_stimulus`
(= 2) different subjects saw it, and it is not in the dataset's `excluded_stimuli.txt`. Nature
Stories ignores `minimum_subjects_per_stimulus`: it requires every subject for every story. This
leaves about 1,000 stimuli each in NSD and Caption Scene.

- Narratives: the 10 tasks of `schema_subtasks` and `notthefall_variants` in `config.yaml` (the schema sub-stories and the two
  scrambled "Not the Fall" versions) are dropped, and scans listed in `scan_exclude.json` are
  excluded. That leaves 18 stories.
- Caption Scene: events flagged `Blank` or `Unmatch` in the run tables, and events with no image
  (`Image` empty or `none`), are dropped. Runs whose BOLD file cannot be loaded are skipped
  whole; `make_caption_scene_manifest.py` prints how many.

**2. Stimulus windows**, only for the event-related datasets:

- Caption Scene: `start_vol = round((onset + onset_shift_s) / TR)` and
  `n_vols = ceil(event_duration_s / TR)` = ceil(12 / 2) = **6 volumes**, with `onset_shift_s = 0`.
  The windows are recorded per event in `results/mind/caption_scene/manifests/csd_events_manifest.tsv`,
  which is kept permanently; no cropped BOLD volume is written to disk.
- NSD: from the design files, `start_vol = onset volume + onset_shift_volumes` (= 2) and
  `n_vols = ceil(4 s / 1.333 s)` = **3 volumes**. They are recorded in `nsd_occurrence_manifest.tsv`.
- The NSD shift places the window around the peak of the BOLD response; the Caption Scene windows
  start at the onset (see "Limitation: the hemodynamic delay" below).
- Narratives and Nature Stories: whole stories. Nature Stories' concatenated `zRresp` is split
  back into stories with corrected boundaries (see "Corrected Nature Stories story boundaries"
  below), and the test story comes from `zPresp`.

**3. Into template space.**

- Narratives: already in MNI.
- NSD: each presentation is mapped `func1pt8 → MNI` (1 mm) with NSD's own transforms (`nsdcode`,
  cubic interpolation).
- Nature Stories: native voxels are mapped to fsaverage with the dataset's `mappers`, keeping only
  voxels with finite data and renormalising the rows.
- Caption Scene: each subject's T1w (`ses-01_run-001`; the four repeated
  T1w scans share one grid and match the mean BOLD image equally well) is registered to
  MNI152NLin6Asym 1 mm (`tpl-MNI152NLin6Asym_res-01_T1w.nii.gz`, downloaded from TemplateFlow
  into `resources/atlases/` by rule `fetch_mni_template`), the space of the Schaefer volume atlas, with ANTs
  `antsRegistrationSyNQuick.sh -t s` (rigid, affine and SyN; seed `random_seed`). The BOLD runs are
  already aligned to that T1w by the dataset authors and share one grid per subject, so the same
  transforms map them to MNI. For every atlas voxel in a parcel, the native BOLD voxel to sample is
  found once per subject by warping native index images onto the atlas grid
  (`antsApplyTransforms`, linear); an atlas voxel is used only if a warped field-of-view mask
  reaches `inside_threshold` (0.999) there. Each run is then sampled at these coordinates volume by
  volume with spline interpolation of order `spline_order` (3, cubic, as NSD), averaged per parcel, and only then cut into event
  windows; this equals cutting first, since every step acts volume by volume. All 200 parcels lie
  fully inside every subject's field of view. A QC plot per subject (`registration/sub-*_t1w_to_mni_qc.png`)
  shows the registered T1w with the template's edges.

**4. Parcellation.** Schaefer 2018, 200 parcels, 7 networks, always in the space of the BOLD data:

| Dataset | Atlas file | Space | How it is applied |
|---|---|---|---|
| Narratives | `tpl-MNI152NLin2009cAsym_res-01_atlas-Schaefer2018_desc-200Parcels7Networks_dseg.nii.gz`, downloaded from TemplateFlow into `resources/atlases/` by `extract_narratives_parcels.py` | MNI152NLin2009cAsym, like the BOLD files | resampled with nearest neighbour onto the BOLD grid |
| NSD | nilearn's `Schaefer2018_200Parcels_7Networks_order_FSLMNI152_1mm.nii.gz`, downloaded by `nilearn.datasets.fetch_atlas_schaefer_2018` | MNI152NLin6Asym (FSL MNI152) | resampled with nearest neighbour onto the BOLD grid |
| Caption Scene | the same nilearn atlas | MNI152NLin6Asym | sampled on its own 1 mm grid (step 3) |
| Nature Stories | the fsaverage annotation | fsaverage | per vertex |

The volume atlas is matched to the BOLD grid by world coordinates only, with no transform between
templates, so each dataset must use the atlas in its own template. The TemplateFlow and nilearn
volume atlases number the parcels the same way: each nilearn parcel's nearest TemplateFlow parcel
has the same index, the colours of all 200 labels agree, and the centroids differ by 1.6 mm
(median, at most 3.1 mm), the difference between the two templates. Only some sub-region names
differ (for example `FrOperIns` and `FrOper`): TemplateFlow ships an older naming, and the
workflow never reads the names. Checked on 2026-10-09.

Each parcel's time series is the **unweighted mean of its voxels** (or vertices).
`get_resampled_parcel_matrix()` refuses images with `sform_code` 0 or 1 (scanner or unknown
coordinates), so native data can no longer be parcellated with the MNI atlas by mistake.

**5. Equal lengths.** Narratives truncates all subjects of a story to the shortest run and lists the
truncated files, with their original lengths, in the job log. This is safe because every subject of
a story has the same `events.tsv`: the stimulus starts at the same time in every run, and the
shortest run ends at the stimulus end (merlin: 33.5 s + 886 s = 919.5 s = 613 TRs × 1.5 s). The
longer runs only add scanning after the story. Five stories are affected: merlin (613–657 TRs),
sherlock (724–746), shapesphysical (309–321), shapessocial (309–316) and slumlordreach
(1205–1223); checked on 2026-09-30. The other datasets require equal lengths and stop with an
error otherwise.

**6. ISC.** For each stimulus and parcel: the Pearson correlation between each subject and the
mean of all other subjects, averaged over subjects (leave-one-subject-out ISC). Every r is
computed as is, with no tolerance and no replacement value. If a time series is exactly constant,
r is undefined (0/0) and `compute_leave_one_out_isc()` in `libraries/compute_isc.py` stops with an
error naming the parcels. No current stimulus has a constant parcel (checked on 2026-10-27 on all
four datasets). The 200 values form the stimulus's brain representation.

- NSD and Caption Scene show the same image to a subject several times (NSD: up to 3, Caption
  Scene: about 2). Each subject's presentations are first **averaged time point by time point**
  (`average_repeats_by_subject()`), so the reference mean never contains the held-out subject's
  own repeats. Averaging also reduces noise: on 40 NSD stimuli, the median ISC is 0.047 with
  averaging and 0.043 with every presentation as a separate observation, and the two parcel
  patterns correlate 0.83 (median).
- Narratives: in `pieman`, 11 of the 75 subjects heard the story twice (86 scans). Their two runs
  are averaged in the same way, after the truncation of step 5.

The average over subjects is the arithmetic mean of r, without a Fisher z-transform. This is on
purpose:

- NSD and Caption Scene correlate windows of only 3 and 6 volumes, so many r values lie near ±1.
  There `arctanh` explodes (≈ 7.25 at r = 0.999999), a single subject would dominate the mean, and
  the standard error of z, `1/sqrt(n - 3)`, is undefined for n = 3.
- For Narratives and Nature Stories the ISC values are small, `tanh(z) ≈ z`, and the two means
  barely differ.
- Downstream, the ISC vectors enter only through top-k neighbours under cosine, Pearson or
  Spearman similarity, which a small shrinkage toward zero hardly affects.

The methods section should state the same.

### Why z-scoring would change (almost) nothing, and what it means for cosine similarity

- **ISC is Pearson-based.** Pearson's r between two time series is unchanged if either series is
  shifted by a constant or multiplied by a positive constant. Z-scoring a parcel time series is
  exactly such a transformation (subtract its mean, divide by its SD). So:
  - z-scoring the **held-out** subject's series changes nothing;
  - z-scoring the **other** subjects' series *before* averaging them into the reference is not
    quite a no-op. Their average becomes a weighted average, each subject weighted by 1/SD.
    Z-scoring therefore changes the leave-one-out ISC only if subjects' SDs differ within a
    parcel, and only through that re-weighting of the reference, never through the correlation
    itself. If all subjects of a parcel have the same SD, it changes nothing at all.

  For Nature Stories this question does not arise, since the data are already z-scored upstream.
- **Cosine similarity is applied later, to different data.** The brain-side cosine, Pearson and
  Spearman similarities (`libraries/compute_similarity.py`) compare the **200-value ISC vectors of
  two stimuli**, not BOLD time series. Z-scoring the BOLD time series reaches that step only
  through the small re-weighting above, which changes the ISC values themselves. Cosine *would* change if the **ISC vectors** themselves
  were z-scored, e.g. across parcels: cosine is not invariant to subtracting a mean, and on
  mean-centred, unit-variance vectors cosine becomes equal to Pearson. The workflow does not do
  this. It computes cosine on the raw ISC vectors, and Pearson (mean-centred) and Spearman (ranks)
  as the two alternatives.
- **Voxel-level z-scoring is different.** Z-scoring *voxels before* averaging them into parcels
  changes the parcel signal, because it gives every voxel equal weight regardless of its variance.
  That is what Nature Stories' upstream z-scoring does. It is part of that dataset's preprocessing,
  not something this workflow adds.

### Why the workflow does not detrend

- Narratives and Nature Stories are already detrended upstream.
- For NSD and Caption Scene, the ISC is computed on windows of only 3 and 6 volumes. Removing a
  linear trend *inside* such a window would take away most of its degrees of freedom: with 3
  points, one residual degree of freedom remains, and every correlation becomes ±1. Drift
  correction would therefore have to be applied to whole runs before cropping. The drift within one
  window is negligible compared with the stimulus response: for NSD, the in-brain mean drifts by
  about 0.07 % over a whole run. The current approach is kept (decision of 2026-09-30).
- The short windows themselves (a correlation over 3 or 6 time points) are a separate
  methodological question. The windows are kept as they are: single-trial GLM betas (NSD) and
  longer event windows were considered and not adopted (decision of 2026-10-02).

### Corrected Nature Stories story boundaries

The ten training stories are released as one matrix, `zRresp` (3737 TRs, stories in alphabetical
order), with their onsets and lengths in `responses/run_onsets.json`. The dataset README says
that each story was z-scored on its own before concatenation, but with these boundaries 7 of the
10 stories are not z-scored. Rule `derive_nature_stories_run_onsets`
(`scripts/derive_nature_stories_run_onsets.py`) recovers the boundaries and writes them to
`responses/new_run_onsets.json` (config key `nature_stories: run_onsets`), the archive's file
with only the onsets and lengths replaced; the parcel manifest and the TextGrid check read it.

For each subject the script reads `zRresp`, leaves out the voxels that contain NaN, and walks
the stories in order: each starts where the previous one ends and ends at the cut, within 3 TRs
of the archive's end, at which the segment has the smallest largest value, over voxels, of
|mean| and |standard deviation − 1|; the last story ends at TR 3737. It stops with an error if
any segment is off by more than 1e-10 or if two subjects disagree. Five boundaries move by
1–2 TRs; the total is unchanged:

| Story | Original onset, length | Corrected onset, length |
|---|---|---|
| alternateithicatom | 0, 345 | 0, 343 |
| avatar | 345, 366 | 343, 367 |
| howtodraw | 711, 353 | 710, 354 |
| naked | 2252, 421 | 2252, 422 |
| odetostepfather | 2673, 406 | 2674, 404 |
| souls | 3079, 355 | 3078, 355 |
| undertheinfluence | 3434, 303 | 3433, 304 |

With these boundaries every story segment has, voxel by voxel, mean 0 and standard deviation 1
to machine precision in all 11 subjects, and moving any boundary by one TR breaks this. The
corrected lengths also match the OpenNeuro `ds003020` release independently
([`nature_stories_stimuli.md`](nature_stories_stimuli.md)).

### Limitation: the hemodynamic delay

The BOLD response to a stimulus is delayed and spread out in time: it starts to rise about 2 s
after the onset, peaks after about 5–6 s and lasts longer than that. The delay varies between
brain regions, subjects and stimuli, and cannot be known exactly for each event. The workflow
does not model the response; it handles the delay differently in each dataset:

- **NSD.** Trials follow each other every 4 s (3 volumes), so a window starting at the onset
  (0–4 s) would mostly hold the response to the one or two trials before. Every window therefore
  starts 2 volumes after the onset (`onset_shift_volumes: 2`) and covers 2.7–6.7 s, around the
  expected peak of the response. The shift is one fixed value for all regions, subjects and
  images, and it does not separate overlapping responses: the window can still hold the end of the
  response to the trial before and the start of the response to the next one. In 81% of the
  retained presentations the trial before is an image shown to that subject only (9.5%: another
  shared image; 9.4%: a blank trial). The shared images are mostly shown at the same point of the
  experiment to every subject (919 of 1000 first presentations at the same session, run and
  volume), but the trial before is the same in all subjects for only 178 of them. Part of each NSD
  ISC can therefore still reflect responses to other images, which differ between subjects.
- **Caption Scene.** The window is not shifted (`onset_shift_s: 0`). The 12 s window (caption
  0–3 s, blank, image 6–9 s, fixation) can begin with the end of the previous trial's response and ends before the response to the image has
  fully developed.
- **Narratives and Nature Stories.** Whole stories of several minutes: the delay affects only
  their first and last seconds.

The NSD numbers were computed on 2026-10-15 from `nsd_occurrence_manifest.tsv` and the NSD design
files (the trial 3 volumes before each retained onset). The methods section should state this
limitation.

The hemodynamic shift test ([additional-tests guide](../guides/additional_tests.md), section 11)
compares windows starting at different times. It was run while the main NSD window still started at
the onset, so its NSD shifts count from the onset: shift 2 is the present main window. The NSD run
of 2026-12-16 (14 vision models, 3 similarity types, whole cortex and visual region; from
`results/tests/hemodynamic_shift/nsd_data_vision_summary_hemodynamic_shift.tsv`) gives, as a
multiple of chance (*k*/999), the median alignment over the models and similarity types:

| Region | *k* | shift 0 | 1 | 2 | 3 | 4 |
|---|---|---|---|---|---|---|
| whole cortex | 5 | 1.00 | 1.60 | 2.10 | 1.24 | 1.30 |
| | 25 | 1.01 | 1.31 | 1.42 | 1.12 | 1.05 |
| | 125 | 1.00 | 1.09 | 1.09 | 1.04 | 1.02 |
| visual region | 5 | 0.94 | 1.54 | 1.80 | 1.16 | 1.32 |
| | 25 | 1.01 | 1.34 | 1.40 | 1.11 | 1.20 |
| | 125 | 1.01 | 1.10 | 1.10 | 1.03 | 1.03 |

With the window at the onset (shift 0) the alignment is at chance. At shifts 1 and 2
(1.3 and 2.7 s) every model aligns better than at shift 0 in nearly every condition (at shift 2, all 14 models with
every similarity type, region and *k*), and shift 2 gives the highest alignment for most models;
at shifts 3 and 4 the alignment falls back towards chance. The gain stays small (at most about
twice chance, at *k* = 5), and the test computes no p-values, so it is not known whether the
shifted alignments differ significantly from chance. The shift of the main window is
justified by the timing of the BOLD response, not by this table: the test was seen before the window
was changed, so the NSD results are not independent of it, and this should be stated with them.

On Caption Scene (run of 2026-12-17, shifts of 1 and 2 volumes, 2 and 4 s; 14 vision and 24 language
models) the median alignment changes little: by at most 6% at *k* = 25 and 125 in every condition.
At *k* = 5 it varies more, without a consistent direction except in the language region, where it
rises at both shifts (cosine: from 0.0035 to about 0.006, with chance at 0.005).

### Overlap between the Caption Scene and NSD images

Both image datasets draw on COCO. Counted by COCO image ID, over the 1000 retained images of each
(the concepts of `results/mind/{caption_scene,nsd_data}/isc_dataframe.parquet`), by the image overlap
test ([`additional_tests.md`](../guides/additional_tests.md), section 5), whose table
`results/tests/image_overlap/image_overlap.tsv` holds every number below (last run on 2026-11-26,
same numbers as the first count on 2026-11-09):

- **13 images are retained in both datasets** (COCO IDs 39196, 61174, 71429, 92001, 100599, 122964,
  283678, 346583, 438751, 449914, 544060, 558788, 579906). The two vision results are therefore
  almost independent in their images.
- All 1000 retained NSD images are NSD's `shared1000` images: the rule of step 1 (at least 2
  subjects) does not restrict to them, but only they are seen by more than one subject.
- Over the full stimulus sets, 7497 of the 9494 Caption Scene images are among NSD's 73,000;
  797 retained Caption Scene images are in NSD, and 111 retained NSD images are in Caption Scene.

IDs: NSD from the `cocoId` column of `nsddata/experiments/nsd/nsd_stim_info_merged.csv`, matched
by `nsdId` = 73k ID − 1 (concept `nsd-NNNNN` holds the 1-based 73k ID of the design files);
Caption Scene from the image file names (`COCO_train2014_000000107885` → 107885). COCO IDs are
unique across the 2014 and 2017 splits. The images may have been cropped differently by each
dataset; only the identity of the source image was compared.

## Changes

Changes to the processing described above, oldest first. The sections above always describe the
current workflow.

### 2026-10-02 10:58 — Caption Scene registered to MNI

Until then no normalisation was applied to Caption Scene: the MNI atlas was matched to each
subject's native grid by world coordinates only. Now each subject's T1w is registered to
MNI152NLin6Asym (step 3).

### 2026-10-02 10:58 — repeated presentations averaged before the ISC

Until then every presentation of an NSD or Caption Scene image counted as a separate observation
in the ISC. Now each subject's presentations are averaged first (step 6). The Narratives `pieman`
repeats followed at 11:16.

### 2026-10-02 11:37 — reliability of the ISC vectors

Step 7 added, with its first measurements and the decision to keep the ISC definition.

### 2026-10-06 16:30 — TODO IDs and dated notes moved out of the body

References to TODO entries were removed, the "before 2026-10-02" notes of steps 3 and 6 moved
to the entries above, and the verification notes of the old attribution block moved to the
sources of section 1. The tolerance of the constant-signal check (step 6) moved here from
`README.md`.

### 2026-10-08 09:43 — reliability of the ISC vectors removed

The developer decided not to use the split-half reliability of the ISC vectors for the time
being, and dropped the "exploratory" label of the NSD and Caption Scene results that rested on it.
Step 7 and its rules were removed. What it said, for the record:

- **Method.** For every stimulus, the subjects were split at random into two halves, the
  leave-one-out ISC computed on each half (same files, truncation and repeat averaging as the
  ISC), and the Pearson r between the two 200-parcel vectors averaged over 100 splits drawn from
  one `default_rng(random_seed)` stream. The Spearman-Brown correction `2r/(1 + r)` estimated the
  reliability at the full number of subjects; a stimulus needed at least 4 subjects.
- **Measurements of 2026-10-02** (NSD with the MNI mapping and the repeat averaging; Caption Scene
  before its registration to MNI):

  | | Narratives | Nature Stories | NSD | Caption Scene |
  |---|---|---|---|---|
  | time points per stimulus (median) | 395 | 358 | 3 | 6 |
  | split-half r (median) | 0.934 | 0.761 | 0.012 | 0.006 |
  | Spearman-Brown r (median, IQR) | 0.966 (0.962–0.978) | 0.864 (0.845–0.893) | 0.025 (−0.067–0.110) | 0.011 (−0.069–0.074) |
  | median \|ISC\| | 0.124 | 0.241 | 0.169 | 0.129 |
  | share of \|ISC\| ≥ 0.9 | 0 | 0 | 0.004 | 0 |

  The story datasets gave highly reliable ISC vectors; the 3- and 6-volume vectors of NSD and
  Caption Scene did not (two halves of the subjects agreed barely above zero).
- **Decision of 2026-10-02**, still in force for the ISC itself: the ISC definition stays as it is
  for all four datasets; single-trial GLM betas (NSD) and longer event windows were considered and
  not adopted. The part of that decision reporting NSD and Caption Scene as exploratory was
  withdrawn on 2026-10-08.

### 2026-10-08 09:44 — Caption Scene sampling parameters set in the config

The field-of-view threshold (0.999) and the spline order (3) of the Caption Scene sampling were
constants in the scripts; they are now `inside_threshold` and `spline_order` under `caption_scene:`
in `config/config.yaml`. The values did not change.

### 2026-10-09 15:14 — Narratives parcellated in its own template

Until then, Narratives used nilearn's Schaefer atlas, which is in MNI152NLin6Asym, while its BOLD
files are in MNI152NLin2009cAsym. Because the atlas is matched by world coordinates only, the
parcel borders were shifted by a few millimetres, mostly at the cortical edge. Narratives now uses
the TemplateFlow copy of the atlas in MNI152NLin2009cAsym. On one run (`sub-001`, `tunnel`), the
old and new parcel time series correlate at 0.98 (median over parcels, at least 0.77). The
Narratives parcel time series, ISC and every result downstream of them must be recomputed.

### 2026-10-12 09:51 — Nature Stories exception in the stimulus selection

Step 1 presented `minimum_subjects_per_stimulus` as applying to every dataset; it now says that
Nature Stories ignores it and requires every subject for every story, as the code does and the
guide already said. The processing did not change.

### 2026-10-12 10:05 — all Caption Scene selection rules listed

Step 1 named only the `Blank` and `Unmatch` flags. `make_caption_scene_manifest.py` also drops
events without an image and skips runs whose BOLD file cannot be loaded; both are now listed.
The processing did not change.

### 2026-10-15 15:26 — hemodynamic delay recorded as a limitation

New section "Limitation: the hemodynamic delay", and a pointer to it in step 2. The NSD and Caption
Scene windows start at the stimulus onset; for NSD, whose trials come every 4 s, the window
mostly holds the response to earlier trials. The developer decided to report this as a
limitation rather than correct it, since the delay of each response cannot be known exactly. The
processing did not change.

### 2026-10-22 18:05 — outdated `pieman` measurement removed

Step 6 quoted the effect of averaging the repeated `pieman` runs (median ISC 0.133 with averaging,
0.125 without, parcel patterns correlated 0.999). It was measured on 2026-10-02 with the
nilearn atlas, before Narratives moved to the TemplateFlow atlas in its own template (entry of
2026-10-09), so it no longer describes the current ISC and was removed. The averaging itself did
not change.

### 2026-10-27 11:09 — near-constant tolerance removed from the ISC

Step 6 used to set r to 0 when either time series varied by at most about 1e-6 of its magnitude,
and any non-finite r to 0. The developer chose to compute every r without manipulation. A check
on all stored parcel time series found no exactly constant signal and only 2 zeroed values, both
in NSD 3-volume windows where the mean of the other subjects varied by less than 0.001 around
1000: `nsd-06445` parcel 39 (r = −0.53) and `nsd-43747` parcel 26 (r = −0.61). Their ISC
changes by 0.067 and 0.076; every other ISC is unchanged. A constant signal now stops the run
instead of giving 0.

### 2026-11-09 14:30 — overlap between the Caption Scene and NSD images

New subsection with the number of COCO images shared by the retained Caption Scene and NSD
stimuli (13 of 1000), counted by COCO image ID, for the methods' comparison of the two vision
datasets. No processing changed.

### 2026-11-16 15:42 — atlas and template downloads, stimulus counts moved here from the README

Step 1 now gives the number of stimuli left in NSD and Caption Scene, step 3 where the MNI template
comes from, and the atlas table how the nilearn atlas is downloaded. These facts were in the
README, which now links here. Nothing in the processing changed.

### 2026-11-25 12:00 — Narratives confound list checked again

The note on the Narratives confound regression in section 1 now gives the list as a second
summary of the paper reports it (eroded CSF and white-matter masks, one regression model) and the
paper's DOI. The methods text still could not be read verbatim, so the note keeps its warning.

### 2026-11-26 12:00 — image overlap counted by an additional test

"Overlap between the Caption Scene and NSD images": the counts are now produced by the
image-overlap additional test instead of a one-off script; its first run (2026-11-26) gives the same
numbers as the count of 2026-11-09.

### 2026-11-27 13:40 — image overlap test

"Overlap between the Caption Scene and NSD images" names its source the image overlap test, like the other additional tests.

### 2026-11-30 16:40 — corrected Nature Stories boundaries derived by the workflow

New section "Corrected Nature Stories story boundaries", moved from the README's section on input
files that need an extra step: the corrected `new_run_onsets.json` used to be produced by the
separate download workflow and is now written by the rule `derive_nature_stories_run_onsets`
of this workflow.

### 2026-12-15 14:25 — hemodynamic shift test

"Limitation: the hemodynamic delay" points to the new hemodynamic shift test, which recomputes the
NSD alignment with shifted windows. The limitation itself is unchanged.

### 2026-12-15 15:15 — `milkywaysynonyms` TR

Section 1: the TR of Narratives is 1.5 s except for the 17 `milkywaysynonyms` scans, whose BOLD
sidecars give a `RepetitionTime` of 1.52 s. The workflow itself does not use the TR; the duration
controls do (`config/duration_length_controls.yaml`).

### 2026-12-16 17:30 — results of the hemodynamic shift test

"Limitation: the hemodynamic delay" gives the NSD results of the hemodynamic shift test (run of
2026-12-16), which replace the note that the test had not been run yet.

### 2026-12-16 18:30 — hemodynamic shift test on Caption Scene

"Limitation: the hemodynamic delay": the hemodynamic shift test now also covers Caption Scene
(shifts of 1 and 2 volumes, not yet run), and the NSD table has its new name.

### 2026-12-18 10:46 — NSD windows shifted by 2 volumes

Step 2 and "Limitation: the hemodynamic delay": the NSD windows start 2 volumes (2.7 s) after the
onset instead of at the onset. This replaces, for NSD, the decision of 2026-10-15 to report the
delay as a limitation without correcting it. The section also gives the Caption Scene results of the
hemodynamic shift test.
