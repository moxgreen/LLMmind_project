# edited with AI assistance: Claude Code, Claude Opus 5.5 (claude-opus-5-5)
# last AI edit: 2026-12-16, see docs/changelog/developers/ for details
from pathlib import Path
import csv
import re

import pandas as pd

BOLD_PATTERN = re.compile(
    r"^sub-(?P<subject>\d+)"
    r"_task-(?P<task>[^_]+)"
    r"(?P<run_tag>_run-[^_]+)?"
    r"_space-(?P<space>[^_]+)"
    r"_res-(?P<resolution>[^_]+)"
    r"_desc-(?P<descriptor>[^_]+)"
    r"_bold\.nii\.gz$"
)

STIMULI_PATTERN = re.compile(
    r"^(?P<task>[^_]+)_transcript\.txt$"
)

AUDIO_STIM_PATTERN = re.compile(
    r"^(?P<task>.+?)_audio$"
)

def normalize_filter(values):
    return set(values) if values else None

def matches(value, allowed_values):
    return allowed_values is None or value in allowed_values

def normalize_stim_value(raw_value):
    stem = Path(str(raw_value)).stem

    # convert "..._audio" -> "..."
    audio_match = AUDIO_STIM_PATTERN.match(stem)
    if audio_match:
        stem = audio_match.group("task")

    return {
        "stimulus_task": stem,
    }

def extract_stimulus_info(events_path):
    if not events_path.exists():
        return {
            "stimulus_task": "",
            "stimulus_status": "missing_events_file",
        }

    try:
        df = pd.read_csv(events_path, sep="\t", dtype=str).fillna("")
    except Exception:
        return {
            "stimulus_task": "",
            "stimulus_status": "events_read_error",
        }

    candidate_columns = ["stim_file", "stimulus", "story", "item"]

    for col in candidate_columns:
        if col not in df.columns:
            continue

        unique_values = sorted({
            v.strip() for v in df[col].tolist()
            if isinstance(v, str) and v.strip()
        })

        if len(unique_values) == 0:
            continue

        if len(unique_values) == 1:
            info = normalize_stim_value(unique_values[0])
            info["stimulus_status"] = "ok"
            return info

        return {
            "stimulus_task": "",
            "stimulus_status": f"ambiguous:{col}:{'|'.join(unique_values)}",
        }

    return {
        "stimulus_task": "",
        "stimulus_status": "no_stimulus_column",
    }

def main():
    cloned_narratives_dataset_dir = snakemake.params["cloned_narratives_dataset_dir"]
    output_path = snakemake.output["manifest"]

    root = Path(cloned_narratives_dataset_dir)
    derivatives_dir = root / "derivatives" / "afni-smooth"

    # subjects are numbered from 001 to the number of subjects in the config
    subjects = [
        f"{number:03d}"
        for number in range(1, snakemake.params["number_of_subjects"] + 1)
    ]
    tasks = snakemake.params["tasks"]
    run_tags = snakemake.params["run_tags"]
    spaces = snakemake.params["spaces"]
    resolutions = snakemake.params["resolutions"]
    descriptors = snakemake.params["descriptors"]

    subject_filter = normalize_filter(subjects)
    task_filter = normalize_filter(tasks)
    run_tag_filter = normalize_filter(run_tags)
    space_filter = normalize_filter(spaces)
    resolution_filter = normalize_filter(resolutions)
    descriptor_filter = normalize_filter(descriptors)

    rows = []

    for path in derivatives_dir.glob("sub-*/func/*.nii.gz"):
        match = BOLD_PATTERN.match(path.name)
        if match is None:
            continue

        info = match.groupdict()
        info["run_tag"] = info["run_tag"] or ""

        events_relpath = (
            f"sub-{info['subject']}/func/"
            f"sub-{info['subject']}_task-{info['task']}{info['run_tag']}_events.tsv"
        )
        events_path = root / events_relpath

        stim_info = extract_stimulus_info(events_path)

        if not matches(info["subject"], subject_filter):
            continue
        if not matches(info["task"], task_filter):
            continue
        if not matches(info["run_tag"], run_tag_filter):
            continue
        if not matches(info["space"], space_filter):
            continue
        if not matches(info["resolution"], resolution_filter):
            continue
        if not matches(info["descriptor"], descriptor_filter):
            continue

        bold_dataset_relpath = path.relative_to(root).as_posix()
        bold_new_relpath = (
            f"derivatives/afni-smooth/sub-{info['subject']}/func/"
            f"sub-{info['subject']}_task-{stim_info['stimulus_task']}{info['run_tag']}"
            f"_space-{info['space']}_res-{info['resolution']}"
            f"_desc-{info['descriptor']}_bold.nii.gz"
        )

        rows.append(
            {
                "filetype": "bold",
                "subject": info["subject"],
                "task": info["task"],
                "stimulus_task": stim_info["stimulus_task"],
                "stimulus_status": stim_info["stimulus_status"],
                "run_tag": info["run_tag"],
                "space": info["space"],
                "resolution": info["resolution"],
                "descriptor": info["descriptor"],
                "dataset_relpath": bold_dataset_relpath,
                "new_relpath": bold_new_relpath,
            }
        )

    for path in root.glob("stimuli/transcripts/*_transcript.txt"):
        match = STIMULI_PATTERN.match(path.name)
        if match is None:
            continue

        info = match.groupdict()
        stimulus_relpath = path.relative_to(root).as_posix()

        rows.append(
            {
                "filetype": "stimulus",
                "subject": "",
                "task": "",
                "stimulus_task": info["task"],
                "stimulus_status": "",
                "run_tag": "",
                "space": "",
                "resolution": "",
                "descriptor": "",
                "dataset_relpath": stimulus_relpath,
                "new_relpath": stimulus_relpath,
            }
        )

    rows.sort(
        key=lambda row: (
            row["filetype"],
            int(row["subject"]) if row["subject"] else 0,
            row["task"],
            row["stimulus_task"],
            row["stimulus_status"],
            row["run_tag"],
            row["space"],
            row["resolution"],
            row["descriptor"],
        )
    )

    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with output_path.open("w", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "filetype",
                "subject",
                "task",
                "stimulus_task",
                "stimulus_status",
                "run_tag",
                "space",
                "resolution",
                "descriptor",
                "dataset_relpath",
                "new_relpath",
            ],
            delimiter="\t",
        )
        writer.writeheader()
        writer.writerows(rows)

if __name__ == "__main__":
    main()