# written with AI assistance: Claude Code, Claude Opus 5.5 (claude-opus-5-5)
# last AI edit: 2026-12-15, see docs/changelog/developers/ for details
import argparse
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

# dataset names as the documentation writes them, in the order of its tables
DATASET_NAMES = {
    "narratives": "Narratives",
    "nature_stories": "Nature Stories",
    "nsd_data": "NSD",
    "caption_scene": "Caption Scene",
}

# per dataset, the presentation manifest's columns of the concept, the subject and the number
# of time points of one presentation (a column, or the parcel file whose length is read)
PRESENTATION_COLUMNS = {
    "narratives": ("task", "subject", "parcel_ts"),
    "nature_stories": ("story", "subject", "length"),
    "nsd_data": ("stimulus_id", "subject", "n_vols"),
    "caption_scene": ("stimulus_id", "subject", "n_vols"),
}

# a relative Markdown link: the target of "](target)"
LINK = re.compile(r"\]\(([^)\s]+)\)")

END_MARKER = "<!-- end of generated table -->"

def time_points(value):
    # a number of time points, or the parcel file whose length is read
    if value.isdigit():
        return int(value)

    return np.load(value, mmap_mode = "r").shape[0]

def dataset_counts(dataset, concepts_path, presentations_path):
    # the counts of one dataset over the concepts that enter the analysis
    concepts = pd.read_csv(concepts_path, sep = "\t")["task"]
    concept_column, subject_column, time_column = PRESENTATION_COLUMNS[dataset]
    presentations = pd.read_csv(presentations_path, sep = "\t", dtype = str)
    presentations = presentations[presentations[concept_column].isin(concepts)].copy()

    if presentations[concept_column].nunique() != len(concepts):
        raise ValueError(f"{presentations_path} lacks concepts of {concepts_path}")

    presentations["time_points"] = presentations[time_column].map(time_points)
    by_concept = presentations.groupby(concept_column)
    subjects_per_concept = by_concept[subject_column].nunique()
    repeats = presentations.groupby([concept_column, subject_column]).size()
    shortest = by_concept["time_points"].min()

    return {
        "dataset": dataset,
        "concepts": len(concepts),
        "subjects": presentations[subject_column].nunique(),
        "presentations": len(presentations),
        "minimum_subjects_per_concept": subjects_per_concept.min(),
        "maximum_subjects_per_concept": subjects_per_concept.max(),
        "mean_presentations_per_subject_and_concept": round(repeats.mean(), 2),
        "maximum_presentations_per_subject_and_concept": repeats.max(),
        "minimum_time_points_per_concept": shortest.min(),
        "maximum_time_points_per_concept": shortest.max(),
    }

def value_range(minimum, maximum):
    return f"{minimum}" if minimum == maximum else f"{minimum}–{maximum}"

def counts_table(counts, config):
    lines = [
        "| Dataset | Concepts *n* | Subjects | Presentations | Subjects per concept "
        "| Presentations per subject and concept | Time points per concept | *k* |",
        "|---|---|---|---|---|---|---|---|",
    ]

    for row in counts.itertuples(index = False):
        repeats = value_range(1, row.maximum_presentations_per_subject_and_concept)

        if row.maximum_presentations_per_subject_and_concept > 1:
            repeats += f" (mean {row.mean_presentations_per_subject_and_concept})"

        subjects = value_range(
            row.minimum_subjects_per_concept,
            row.maximum_subjects_per_concept,
        )
        time_points = value_range(
            row.minimum_time_points_per_concept,
            row.maximum_time_points_per_concept,
        )
        k = config[row.dataset]["number_of_neighbours"]
        k = ", ".join(str(value) for value in np.atleast_1d(k))
        lines.append(
            f"| {DATASET_NAMES[row.dataset]} | {row.concepts} | {row.subjects} "
            f"| {row.presentations} | {subjects} | {repeats} | {time_points} | {k} |"
        )

    return "\n".join(lines)

def models_table(models):
    modalities = pd.Series([model["modality"] for model in models.values()])
    lines = [
        f"{len(models)} models, {(modalities == 'language').sum()} language and "
        f"{(modalities == 'vision').sum()} vision, from `config/config.yaml` "
        "(`models:`):",
        "",
        "| Model | Modality | Parameters (millions) | Hugging Face ID | Quantisation |",
        "|---|---|---|---|---|",
    ]

    for model in models.values():
        quantisation = (model["quantization_method"] or "none").replace("bit", "-bit")
        lines.append(
            f"| {model['name']} | {model['modality']} | {model['parameters_millions']} "
            f"| `{model['hf_name']}` | {quantisation} |"
        )

    return "\n".join(lines)

def replace_block(text, name, content):
    # replace the lines between "<!-- generated: name -->" and the end marker
    start_marker = f"<!-- generated: {name} -->"
    start = text.index(start_marker) + len(start_marker)
    end = text.index(END_MARKER, start)

    return f"{text[:start]}\n{content}\n{text[end:]}"

def parameter_problems(text, config):
    # each row of the parameter table (section 4) must contain its config values
    section = text[text.index("## 4. "):text.index("## 5. ")]
    rows = {
        line.split("|")[1].strip(): line.lower()
        for line in section.splitlines()
        if line.startswith("| ")
    }
    atlas = config["atlas"]
    expected = {
        "Brain atlas": [
            f"{atlas['n_rois']} parcels",
            f"{atlas['yeo_networks']} networks",
        ],
        "Minimum subjects per stimulus": [
            f"{config['minimum_subjects_per_stimulus']} (",
            f"all {config['nature_stories']['subjects']}",
        ],
        "Regions": [f"{len(parcels)} parcels" for parcels in atlas["regions"].values()],
        "Text chunks": [
            f"at most {config['max_chunk_length']} tokens",
            f"overlap {config['chunk_overlap']}",
        ],
        "Similarity types": config["similarity_types"],
        "Relabellings *N*": [
            f"{config['number_of_relabellings']:,}",
            f"seed {config['random_seed']}",
        ],
    }

    return [
        f"study_overview.md, section 4, row {label!r}: expected {value!r}"
        for label, values in expected.items()
        for value in values
        if value.lower() not in rows.get(label, "")
    ]

def broken_links(paths):
    return [
        f"{path}: broken link {target}"
        for path in paths
        for target in LINK.findall(path.read_text())
        if not target.startswith(("http://", "https://", "mailto:", "#"))
        and not (path.parent/target.split("#")[0]).exists()
    ]

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config_json",
                        required = True,
                        help = "The workflow's configuration, as JSON")
    parser.add_argument("--datasets",
                        nargs = "+",
                        required = True)
    parser.add_argument("--concepts",
                        nargs = "+",
                        required = True,
                        help = "Per dataset, the isc_inputs.tsv manifest of its concepts")
    parser.add_argument("--presentations",
                        nargs = "+",
                        required = True,
                        help = "Per dataset, the manifest with one row per presentation")
    parser.add_argument("--study_overview",
                        required = True)
    parser.add_argument("--documentation",
                        nargs = "+",
                        required = True,
                        help = "Markdown files and folders whose links are checked")
    parser.add_argument("--dataset_counts",
                        required = True)
    args = parser.parse_args()

    # count the datasets and save the counts
    config = json.loads(args.config_json)
    counts = pd.DataFrame(
        [
            dataset_counts(dataset, concepts, presentations)
            for dataset, concepts, presentations in zip(
                args.datasets,
                args.concepts,
                args.presentations,
            )
        ]
    )
    counts = counts.set_index("dataset").loc[list(DATASET_NAMES)].reset_index()
    counts.to_csv(args.dataset_counts, sep = "\t", index = False)

    # regenerate the tables of the study overview
    study_overview = Path(args.study_overview)
    text = study_overview.read_text()
    text = replace_block(text, "dataset counts", counts_table(counts, config))
    text = replace_block(text, "models", models_table(config["models"]))
    study_overview.write_text(text)

    # check the parameter table and the links
    markdown_files = [
        markdown_file
        for path in map(Path, args.documentation)
        for markdown_file in (sorted(path.rglob("*.md")) if path.is_dir() else [path])
    ]
    problems = parameter_problems(text, config) + broken_links(markdown_files)

    if problems:
        raise SystemExit("Documentation problems:\n" + "\n".join(problems))

    print(f"Documentation checked: {len(markdown_files)} Markdown files")

if __name__ == "__main__":
    main()
