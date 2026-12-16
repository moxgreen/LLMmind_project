# written with AI assistance: Claude Code, Claude Opus 5.5 (claude-opus-5-5)
# last AI edit: 2026-12-15, see docs/changelog/developers/ for details
import argparse
import json

import numpy as np
import pandas as pd

from libraries.compute_isc import (
    average_repeats_by_subject,
    compute_leave_one_out_isc,
    single_value,
)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest",
                        required = True)
    parser.add_argument("--event_meta",
                        required = True)
    parser.add_argument("--release_tasks",
                        nargs = "*",
                        default = [],
                        help = "task=release_task for the tasks that event_meta.json names differently")
    parser.add_argument("--tasks",
                        nargs = "+",
                        required = True)
    parser.add_argument("--story_isc",
                        nargs = "+",
                        required = True,
                        help = "one output file per task, in the order of --tasks")
    parser.add_argument("--story_window",
                        required = True)
    args = parser.parse_args()

    # load the retained scans and the story onsets and durations of the release, in volumes
    manifest = pd.read_csv(args.manifest, sep = "\t", dtype = {"subject": str})

    with open(args.event_meta) as f:
        event_meta = json.load(f)

    release_tasks = dict(item.split("=") for item in args.release_tasks)
    rows = []

    for task, story_isc in zip(args.tasks, args.story_isc):
        # the story windows of the task: one, or two for slumlordreach (slumlord, reach),
        # joined without the volumes between them
        windows = sorted(
            (event["onset"], event["onset"] + event["duration"])
            for event in event_meta[release_tasks.get(task, task)].values()
        )
        scans = manifest[manifest["task"] == task]
        arrays = [np.load(path) for path in scans["parcel_ts"]]
        shortest = min(array.shape[0] for array in arrays)

        if windows[-1][1] > shortest:
            raise ValueError(
                f"Task {task}: the story ends at volume {windows[-1][1]}, after the "
                f"end of the shortest scan ({shortest} volumes)"
            )

        # crop every scan to the story, average each subject's repeats, compute the ISC
        cropped = [
            np.concatenate([array[start:end] for start, end in windows])
            for array in arrays
        ]
        cropped = average_repeats_by_subject(cropped, scans["subject"].tolist())
        isc = compute_leave_one_out_isc(np.stack(cropped, axis = 0).astype(np.float32))
        np.save(story_isc, isc)

        whole_scan = np.load(single_value(scans, "isc_npy", f"Task {task}"))
        rows.append(
            {
                "task": task,
                "scan_volumes": shortest,
                "story_onset_volume": windows[0][0],
                "story_end_volume": windows[-1][1],
                "story_volumes": sum(end - start for start, end in windows),
                "mean_isc_whole_scan": round(float(whole_scan.astype(float).mean()), 6),
                "mean_isc_story_window": round(float(isc.astype(float).mean()), 6),
            }
        )

    # save the windows and the mean ISC of every task
    pd.DataFrame(rows).to_csv(args.story_window, sep = "\t", index = False)

if __name__ == "__main__":
    main()
