# written with AI assistance: Claude Code, Claude Opus 5.5 (claude-opus-5-5)
# last AI edit: 2026-11-30, see docs/changelog/developers/ for details
import argparse
import json
from pathlib import Path

import h5py
import numpy as np

# largest shift, in TRs, searched around each story end of the archive's run_onsets.json
MAX_SHIFT = 3

# largest |mean| or |standard deviation - 1| allowed in a story segment of zRresp
TOLERANCE = 1e-10

def z_score_error(responses, start, end):
    # how far a segment is from voxelwise mean 0 and standard deviation 1
    segment = responses[start:end]

    return max(
        np.abs(segment.mean(axis = 0)).max(),
        np.abs(segment.std(axis = 0) - 1).max(),
    )

def story_boundaries(responses, train_stories, total_train_trs, subject):
    # walk the stories in order: each starts where the previous one ends and ends at the cut,
    # near the archive's end, that leaves the segment z-scored; the last ends with zRresp
    boundaries = []
    start = 0

    for index, story in enumerate(train_stories):
        if index == len(train_stories) - 1:
            end = total_train_trs
        else:
            nominal_end = story["onset"] + story["length"]
            end = min(
                range(nominal_end - MAX_SHIFT, nominal_end + MAX_SHIFT + 1),
                key = lambda cut: z_score_error(responses, start, cut),
            )

        error = z_score_error(responses, start, end)

        if error > TOLERANCE:
            raise ValueError(
                f"{subject}: no cut within {MAX_SHIFT} TRs leaves story "
                f"{story['story']} z-scored (error {error:.1e})"
            )

        boundaries.append((start, end - start))
        start = end

    return boundaries

def main():
    parser = argparse.ArgumentParser(description = "Derive the corrected Nature Stories run onsets")
    parser.add_argument("--run_onsets",
                        required = True,
                        help = "The archive's run_onsets.json")
    parser.add_argument("--bold_files",
                        required = True,
                        nargs = "+",
                        help = "The subjects' S??_BOLD.hdf files")
    parser.add_argument("--output",
                        required = True,
                        help = "Output JSON file")
    args = parser.parse_args()

    # load the archive's onsets
    run_onsets = json.loads(Path(args.run_onsets).read_text())
    train_stories = run_onsets["train_stories"]

    # derive the boundaries from every subject, leaving out voxels that contain NaN
    boundaries = None

    for bold_file in args.bold_files:
        subject = Path(bold_file).name.split("_")[0]

        with h5py.File(bold_file, "r") as f:
            responses = f["zRresp"][:]

        responses = responses[:, ~np.isnan(responses).any(axis = 0)]

        subject_boundaries = story_boundaries(
            responses = responses,
            train_stories = train_stories,
            total_train_trs = run_onsets["total_train_trs"],
            subject = subject,
        )

        if boundaries is not None and subject_boundaries != boundaries:
            raise ValueError(
                f"{subject}: story boundaries {subject_boundaries} differ from "
                f"those of {Path(args.bold_files[0]).name}: {boundaries}"
            )

        boundaries = subject_boundaries
        print(f"{subject}: {boundaries}")
        del responses

    # save the archive's onsets with only the onsets and lengths replaced
    for story, (onset, length) in zip(train_stories, boundaries):
        story["onset"] = onset
        story["length"] = length

    Path(args.output).write_text(
        json.dumps(run_onsets, indent = 4) + "\n"
    )

main()
