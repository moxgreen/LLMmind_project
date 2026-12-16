# written with AI assistance: Claude Code, Claude Opus 5.5 (claude-opus-5-5)
# last AI edit: 2026-12-15, see docs/changelog/developers/ for details
import argparse
import json
import re

import numpy as np
import pandas as pd

from libraries.compute_isc import single_value

# the acquisition fields of the BOLD sidecars that must be the same for every scan of a task
SIDECAR_FIELDS = [
    "ManufacturersModelName",
    "ReceiveCoilName",
    "SequenceName",
    "EchoTime",
    "RepetitionTime",
]
# the fields that tell the three protocols apart
PROTOCOL_FIELDS = SIDECAR_FIELDS[:4]

def time_window_note(task, volumes, seconds, story, settings):
    # the note of the time-window table: for Shapes, how the scan compares with its story
    if story["task"] not in settings["shapes_tasks"]:
        return (
            "Pipeline truncates runs only at the end (shortest run); no leading "
            "trimming applied."
        )

    silences = "+".join(f"{s}s" for s in settings["shapes_silences_seconds"])

    return (
        f"FULL RUN INCLUDED ({volumes} TRs = {seconds:.1f}s vs "
        f"~{story['story_volumes']} TRs / {story['story_seconds']:g}s story duration): "
        f"intro ({settings['shapes_introduction_seconds']}s) and silences ({silences}) "
        "are included in the ISC computation."
    )

def run_tag(parcel_ts):
    # the run of a scan, from its parcel file name: "" or "_run-1", as in the BOLD file name
    run_label = re.search(r"_(norun|run-\d+)_space-", parcel_ts).group(1)

    return "" if run_label == "norun" else f"_{run_label}"

def check_protocols(manifest, settings, repetition_times):
    # read the sidecar of every scan; one value per task, matching its protocol and TR
    sidecars = []

    for scan in manifest.itertuples():
        task = settings["release_tasks"].get(scan.task, scan.task)
        path = settings["bold_sidecar_pattern"].format(
            subject = scan.subject.removeprefix("sub-"),
            task = task,
            run_tag = run_tag(scan.parcel_ts),
        )

        with open(path) as f:
            sidecar = json.load(f)

        sidecars.append({"task": scan.task, **{k: sidecar[k] for k in SIDECAR_FIELDS}})

    sidecars = pd.DataFrame(sidecars)
    tasks = pd.DataFrame(
        [
            {
                "task": task,
                "protocol": settings["acquisition"][task]["protocol"],
                **{
                    field: single_value(group, field, f"Task {task}")
                    for field in SIDECAR_FIELDS
                },
            }
            for task, group in sidecars.groupby("task")
        ]
    )
    scanner_models = {
        protocol: values["scanner_model"]
        for protocol, values in settings["protocols"].items()
    }
    errors = [
        f"{row.task}: sidecars report {row.ManufacturersModelName}, protocol "
        f"{row.protocol} is on the {scanner_models[row.protocol]}"
        for row in tasks.itertuples()
        if row.ManufacturersModelName != scanner_models[row.protocol]
    ]
    errors += [
        f"{row.task}: sidecars report a TR of {row.RepetitionTime} s, the config "
        f"{repetition_times[row.task]} s"
        for row in tasks.itertuples()
        if row.RepetitionTime != repetition_times[row.task]
    ]
    signatures = tasks.groupby("protocol")[PROTOCOL_FIELDS].nunique()
    errors += [
        f"protocol {protocol}: its tasks differ in the sidecars"
        for protocol in signatures.index[(signatures > 1).any(axis = 1)]
    ]

    if tasks[PROTOCOL_FIELDS].drop_duplicates().shape[0] != len(signatures):
        errors.append("two protocols of the config have the same sidecar values")

    if errors:
        raise ValueError("Sidecars disagree with the config:\n" + "\n".join(errors))

def prior_viewing(participants, subjects, shapes_tasks):
    # per Shapes task: retained subjects who saw the animation before or after the story;
    # the condition of a Shapes scan is the order of its three parts, for example
    # "movie-physical-social", and the story part is the task name without "shapes"
    conditions = {}

    for row in participants.itertuples():
        for task, condition in zip(row.task.split(","), row.condition.split(",")):
            conditions[(row.participant_id, task)] = condition.split("-")

    rows = []

    for task in shapes_tasks:
        story = task.removeprefix("shapes")
        before = [
            conditions[(subject, task)].index("movie")
            < conditions[(subject, task)].index(story)
            for subject in sorted(subjects[task])
        ]
        rows.append(
            {
                "task": task,
                "n_subjects": len(before),
                "n_movie_before_story": sum(before),
                "n_movie_after_story": len(before) - sum(before),
            }
        )

    return pd.DataFrame(rows)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest",
                        required = True)
    parser.add_argument("--story_window",
                        required = True)
    parser.add_argument("--participants_table",
                        required = True)
    parser.add_argument("--settings",
                        required = True,
                        help = "JSON: shapes_tasks, site, protocols, acquisition, release_tasks, bold_sidecar_pattern, Shapes introduction and silences")
    parser.add_argument("--repetition_time",
                        type = float,
                        required = True)
    parser.add_argument("--repetition_time_exceptions",
                        nargs = "*",
                        default = [],
                        help = "task=seconds for the tasks scanned with another repetition time")
    parser.add_argument("--temporal_windows",
                        required = True)
    parser.add_argument("--overlap_counts",
                        required = True)
    parser.add_argument("--overlap_jaccard",
                        required = True)
    parser.add_argument("--shapes_overlap",
                        required = True)
    parser.add_argument("--shapes_overlap_details",
                        required = True)
    parser.add_argument("--prior_viewing",
                        required = True)
    parser.add_argument("--task_table",
                        required = True)
    args = parser.parse_args()

    # load the retained scans, their lengths, the mean ISC of each task and the settings
    settings = json.loads(args.settings)
    shapes_tasks = settings["shapes_tasks"]
    manifest = pd.read_csv(args.manifest, sep = "\t", dtype = {"subject": str})
    manifest["subject"] = "sub-" + manifest["subject"]
    manifest["volumes"] = [
        np.load(path, mmap_mode = "r").shape[0]
        for path in manifest["parcel_ts"]
    ]
    isc = {
        task: np.load(path).astype(float)
        for task, path in manifest.groupby("task")["isc_npy"].first().items()
    }
    tasks = sorted(isc)
    subjects = {task: set(group) for task, group in manifest.groupby("task")["subject"]}
    exceptions = dict(item.split("=") for item in args.repetition_time_exceptions)
    repetition_times = {
        task: float(exceptions.get(task, args.repetition_time))
        for task in tasks
    }
    stories = pd.read_csv(args.story_window, sep = "\t").set_index("task")
    participants = pd.read_csv(
        args.participants_table,
        sep = "\t",
        dtype = str,
        keep_default_na = False,
    )

    # point 3 first: stop before writing anything if the sidecars disagree with the config
    check_protocols(manifest, settings, repetition_times)

    # point 1: the scan lengths entering the ISC, and where the story lies in them
    windows = []

    for task in tasks:
        volumes = manifest.loc[manifest["task"] == task, "volumes"]
        tr = repetition_times[task]
        seconds = round(volumes.min()*tr, 2)
        story = {
            "task": task,
            "story_volumes": stories.loc[task, "story_volumes"],
            "story_seconds": stories.loc[task, "story_volumes"]*tr,
        }
        windows.append(
            {
                "story": task,
                "n_subjects": len(subjects[task]),
                "n_runs": len(volumes),
                "n_repeated_runs_averaged": len(volumes) - len(subjects[task]),
                "tr_sec": tr,
                "min_tr_used_for_isc": volumes.min(),
                "max_tr_before_trunc": volumes.max(),
                "median_tr_before_trunc": float(volumes.median()),
                "n_distinct_run_lengths": volumes.nunique(),
                "max_trailing_tr_truncated": volumes.max() - volumes.min(),
                "duration_used_isc_sec": seconds,
                "duration_max_run_sec": round(volumes.max()*tr, 2),
                "task_meta_onset_sec": round(
                    stories.loc[task, "story_onset_volume"]*tr,
                    2,
                ),
                "task_meta_duration_sec": round(story["story_seconds"], 2),
                "diagnostic_note": time_window_note(
                    task,
                    volumes.min(),
                    seconds,
                    story,
                    settings,
                ),
            }
        )

    windows = pd.DataFrame(windows)

    # point 2: the subjects shared by every pair of tasks, and by the Shapes tasks
    counts = pd.DataFrame(
        [[len(subjects[a] & subjects[b]) for b in tasks] for a in tasks],
        index = pd.Index(tasks, name = "story"),
        columns = tasks,
    )
    jaccard = pd.DataFrame(
        [
            [
                round(len(subjects[a] & subjects[b])/len(subjects[a] | subjects[b]), 4)
                for b in tasks
            ]
            for a in tasks
        ],
        index = counts.index,
        columns = tasks,
    )
    physical, social = (subjects[task] for task in shapes_tasks)
    shapes = physical | social
    others = set().union(
        *(subjects[task] for task in tasks if task not in shapes_tasks)
    )
    overlap = pd.DataFrame(
        [
            {
                "story": task,
                "n_subjects": len(subjects[task]),
                "overlap_shapesphysical": len(subjects[task] & physical),
                "overlap_shapessocial": len(subjects[task] & social),
                "overlap_any_shapes": len(subjects[task] & shapes),
                "pct_of_this_story_in_shapes": round(
                    100*len(subjects[task] & shapes)/len(subjects[task]),
                    2,
                ),
                "pct_of_shapes_union_in_this_story": round(
                    100*len(subjects[task] & shapes)/len(shapes),
                    2,
                ),
            }
            for task in tasks
        ]
    ).sort_values(["overlap_any_shapes", "story"], ascending = [False, True])
    details = {
        "n_shapesphysical": len(physical),
        "n_shapessocial": len(social),
        "n_both_shapes": len(physical & social),
        "n_union_shapes": len(shapes),
        "jaccard_phys_vs_soc": round(len(physical & social)/len(shapes), 4),
        "only_in_shapesphysical": sorted(physical - social),
        "only_in_shapessocial": sorted(social - physical),
        "n_shapes_subjects_only_in_shapes": len(shapes - others),
        "n_shapes_subjects_also_in_other_stories": len(shapes & others),
        "pct_shapes_subjects_also_in_other_stories": round(
            100*len(shapes & others)/len(shapes),
            2,
        ),
        "other_stories_with_nonzero_shapes_overlap": [
            {
                "story": row.story,
                "overlap_any_shapes": row.overlap_any_shapes,
                "overlap_shapesphysical": row.overlap_shapesphysical,
                "overlap_shapessocial": row.overlap_shapessocial,
            }
            for row in overlap.itertuples()
            if row.story not in shapes_tasks and row.overlap_any_shapes > 0
        ],
    }
    viewing = prior_viewing(participants, subjects, shapes_tasks)

    # point 3: one row per task, with the acquisition labels of the config
    labels = {
        protocol: values["label"]
        for protocol, values in settings["protocols"].items()
    }
    table = pd.DataFrame(
        {
            "story": tasks,
            "tr_used_for_isc": windows["min_tr_used_for_isc"],
            "duration_used_sec": windows["duration_used_isc_sec"],
            "n_subjects_Sc": windows["n_subjects"],
            "mean_isc_200": [round(float(isc[task].mean()), 6) for task in tasks],
            "scanner_institution": settings["site"],
            "scanner_model": [
                labels[settings["acquisition"][task]["protocol"]]
                for task in tasks
            ],
            "acq_period": [settings["acquisition"][task]["period"] for task in tasks],
        }
    )

    # save the tables
    windows.to_csv(args.temporal_windows, sep = "\t", index = False)
    counts.to_csv(args.overlap_counts, sep = "\t")
    jaccard.to_csv(args.overlap_jaccard, sep = "\t")
    overlap.to_csv(args.shapes_overlap, sep = "\t", index = False)
    viewing.to_csv(args.prior_viewing, sep = "\t", index = False)
    table.to_csv(args.task_table, sep = "\t", index = False)

    with open(args.shapes_overlap_details, "w") as f:
        json.dump(details, f, indent = 2, default = int)

if __name__ == "__main__":
    main()
