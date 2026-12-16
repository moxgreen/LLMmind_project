# written with AI assistance: Claude Code, Claude Opus 5.5 (claude-opus-5-5)
# last AI edit: 2026-12-16, see docs/changelog/developers/ for details
import argparse
from itertools import product

import numpy as np
import pandas as pd

from libraries.compute_alignment import compute_alignment_scores
from libraries.compute_isc import average_repeats_by_subject, compute_leave_one_out_isc
from libraries.compute_nearest_neighbours import (
    compute_blockwise_topk_from_embeddings,
    read_nearest_neighbours,
    slice_top_k_neighbours,
)
from libraries.compute_similarity import normalize_fn_for_similarity_type
from libraries.parquet_io import read_parquet

# largest difference allowed between the shift-0 alignment and the published one
TOLERANCE = 1e-6

def presentations_by_stimulus(manifest_path):
    # per stimulus, the parcel series of its presentations and their subjects, in the order of
    # the main pipeline's ISC manifest (subject, then repetition)
    manifest = pd.read_csv(manifest_path, sep = "\t")
    manifest = manifest.sort_values(["stimulus_id", "subject", "repetition"])
    presentations = {}

    for stimulus, group in manifest.groupby("stimulus_id", sort = False):
        arrays = [np.load(path) for path in group["parcel_time_series"]]

        for path, array, n_vols in zip(
            group["parcel_time_series"],
            arrays,
            group["n_vols"],
        ):
            if array.shape[0] != n_vols:
                raise ValueError(
                    f"Expected {n_vols} volumes, got {array.shape[0]}: {path}"
                )

        presentations[stimulus] = (arrays, group["subject"].astype(str).tolist())

    return presentations, int(manifest["n_vols"].iloc[0])

def shifted_isc(presentations, concepts, shift, window):
    # the concepts x parcels ISC of the window starting `shift` volumes after the onset, as
    # compute_isc_from_files computes it
    rows = []

    for concept in concepts:
        arrays, subjects = presentations[concept]
        averaged = average_repeats_by_subject(
            [array[shift:shift + window] for array in arrays],
            subjects,
        )
        rows.append(compute_leave_one_out_isc(np.stack(averaged).astype(np.float32)))

    return np.asarray(rows, dtype = np.float64)

def brain_neighbours(isc, concepts, similarity_type, number_of_neighbours):
    # the brain nearest-neighbour table of compute_isc_nearest_neighbours.py, in memory
    indices, _ = compute_blockwise_topk_from_embeddings(
        isc,
        number_of_neighbours,
        normalize_fn_for_similarity_type(similarity_type),
    )

    return pd.DataFrame(
        {
            "concept": np.repeat(concepts, number_of_neighbours),
            "neighbour": concepts[indices].reshape(-1),
        }
    )

def require_published(model_level, summary_path, dataset, stimuli_type, brain_region):
    # shift 0 is the main pipeline's window, so it must reproduce the published alignment
    published = pd.read_csv(summary_path, sep = "\t")
    published = published[
        (published["dataset"] == dataset)
        & (published["stimuli_type"] == stimuli_type)
        & (published["statistic"] == "observed_average_alignment_score")
    ].set_index(["similarity_type", "number_of_neighbours", "model"])["value"]
    shift_0 = model_level[
        (model_level["brain_region"] == brain_region)
        & (model_level["shift_volumes"] == 0)
    ].set_index(["similarity_type", "number_of_neighbours", "model"])["alignment"]
    difference = (shift_0 - published.astype(float).reindex(shift_0.index)).abs().max()

    if not difference <= TOLERANCE:
        raise ValueError(
            f"Shift 0 differs from the published {brain_region} alignment by up to "
            f"{difference}"
        )

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset",
                        required = True)
    parser.add_argument("--stimuli_type",
                        required = True,
                        help = "Stimulus type of the models, also the name of the brain region")
    parser.add_argument("--manifest",
                        required = True,
                        help = "Parcel manifest of the longer windows")
    parser.add_argument("--brain_embeddings",
                        required = True,
                        help = "The main pipeline's ISC dataframe, for its concepts and their order")
    parser.add_argument("--models",
                        nargs = "+",
                        required = True)
    parser.add_argument("--similarity_types",
                        nargs = "+",
                        required = True)
    parser.add_argument("--model_neighbours",
                        nargs = "+",
                        required = True,
                        help = "Model nearest-neighbour files, similarity type by model")
    parser.add_argument("--numbers_of_neighbours",
                        type = int,
                        nargs = "+",
                        required = True)
    parser.add_argument("--shifts_volumes",
                        type = int,
                        nargs = "+",
                        required = True)
    parser.add_argument("--region_parcels",
                        type = int,
                        nargs = "+",
                        required = True,
                        help = "1-based Schaefer label IDs of the region of the stimulus type")
    parser.add_argument("--n_rois",
                        type = int,
                        required = True)
    parser.add_argument("--whole_cortex_summary",
                        required = True)
    parser.add_argument("--region_summary",
                        required = True)
    parser.add_argument("--model_level",
                        required = True)
    parser.add_argument("--summary",
                        required = True)
    args = parser.parse_args()

    # load the presentations and the main pipeline's concepts
    if 0 not in args.shifts_volumes:
        raise ValueError(
            "The shifts must include 0, which is checked against the pipeline"
        )

    presentations, n_vols = presentations_by_stimulus(args.manifest)
    window = n_vols - max(args.shifts_volumes)
    concepts = read_parquet(args.brain_embeddings).index.to_numpy()
    largest_k = max(args.numbers_of_neighbours)
    model_neighbours = {
        key: read_nearest_neighbours(path, largest_k)
        for key, path in zip(
            product(args.similarity_types, args.models),
            args.model_neighbours,
        )
    }

    # model-level alignment of every shift, brain region, similarity type, k and model
    rows = []

    for shift in args.shifts_volumes:
        whole_cortex = shifted_isc(presentations, concepts, shift, window)

        if whole_cortex.shape[1] != args.n_rois:
            raise ValueError(
                f"Expected {args.n_rois} parcels, got {whole_cortex.shape[1]}"
            )

        brains = {
            "whole_cortex": whole_cortex,
            args.stimuli_type: whole_cortex[
                :,
                np.asarray(sorted(args.region_parcels)) - 1,
            ],
        }

        for (brain_region, isc), similarity_type in product(
            brains.items(),
            args.similarity_types,
        ):
            brain = brain_neighbours(isc, concepts, similarity_type, largest_k)

            for k, model in product(args.numbers_of_neighbours, args.models):
                model_k = model_neighbours[(similarity_type, model)]
                scores = compute_alignment_scores(
                    slice_top_k_neighbours(brain, k),
                    slice_top_k_neighbours(model_k, k),
                    k,
                )
                rows.append(
                    {
                        "brain_region": brain_region,
                        "similarity_type": similarity_type,
                        "number_of_neighbours": k,
                        "model": model,
                        "shift_volumes": shift,
                        "alignment": scores["alignment_score"].mean(),
                    }
                )

        print(f"Shift {shift}: alignment computed")

    model_level = pd.DataFrame(rows)

    # check shift 0 against the published results
    for summary_path, brain_region in [
        (args.whole_cortex_summary, "whole_cortex"),
        (args.region_summary, args.stimuli_type),
    ]:
        require_published(
            model_level,
            summary_path,
            args.dataset,
            args.stimuli_type,
            brain_region,
        )

    # save one row per model with one column per shift, and the summary over the models
    keys = ["brain_region", "similarity_type", "number_of_neighbours"]
    wide = model_level.pivot(
        index = keys + ["model"],
        columns = "shift_volumes",
        values = "alignment",
    )
    wide.columns = [f"alignment_shift_{shift}" for shift in wide.columns]
    wide.reset_index().to_csv(args.model_level, sep = "\t", index = False)

    shift_0 = model_level[model_level["shift_volumes"] == 0]
    model_level = model_level.merge(
        shift_0[keys + ["model", "alignment"]],
        on = keys + ["model"],
        suffixes = ("", "_shift_0"),
    )
    model_level["above_shift_0"] = (
        model_level["alignment"] > model_level["alignment_shift_0"]
    )
    summary = (
        model_level.groupby(keys + ["shift_volumes"], sort = False)
        .agg(
            median_alignment = ("alignment", "median"),
            minimum_alignment = ("alignment", "min"),
            maximum_alignment = ("alignment", "max"),
            models = ("model", "count"),
            models_above_shift_0 = ("above_shift_0", "sum"),
        )
        .reset_index()
    )
    summary.to_csv(args.summary, sep = "\t", index = False)

if __name__ == "__main__":
    main()
