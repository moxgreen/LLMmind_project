# written with AI assistance: Claude Code, Claude Opus 5.5 (claude-opus-5-5)
# last AI edit: 2026-12-14, see docs/changelog/developers/ for details

# the Narratives model-level nearest-neighbour test with related tasks controlled: the
# neighbours shared by brain and model split into pairs of tasks of the same block and the
# others, and the test repeated with each task's own block excluded from its candidates, on
# all tasks and without the Shapes tasks
import argparse

import numpy as np
import pandas as pd

from libraries.compute_statistics import (
    benjamini_hochberg,
    empirical_upper_tail_p_value,
    model_level_significance,
)
from libraries.manage_model_metadata import model_key
from libraries.relabelled_rsa import (
    PUBLISHED_TOLERANCE,
    draw_permutations,
    similarity_matrices,
)
from libraries.summarise_model_level import summarise_model_level

DATASET = "narratives"

def top_k(similarity, excluded, k):
    # the k most similar candidates of every row, skipping the excluded pairs; on one
    # matrix or a stack of them
    masked = np.where(excluded, -np.inf, similarity)

    return np.argpartition(masked, -k, axis = -1)[..., -k:]

def shared_neighbours(brain, model, same_block, excluded, k, permutations):
    # per permutation (the first is the identity, i.e. the observed labels), the neighbours
    # shared by the brain and the relabelled model, all of them and those of the same block;
    # relabelling permutes the rows and columns of the model matrix together, which equals
    # the pipeline's relabelling of the model's neighbour lists
    tasks = np.arange(len(brain))
    brain_mask = np.zeros(brain.shape, dtype = bool)
    brain_mask[tasks[:, None], top_k(brain, excluded, k)] = True

    relabelled = model[permutations[:, :, None], permutations[:, None, :]]
    model_neighbours = top_k(relabelled, excluded, k)
    rows = tasks[None, :, None]
    shared = brain_mask[rows, model_neighbours]
    same = shared & same_block[rows, model_neighbours]

    return shared.sum(axis = (1, 2)), same.sum(axis = (1, 2))

def test_row(observed, null, number_of_tasks, k):
    return {
        "shared": int(observed),
        "null_mean_shared": null.mean(),
        "alignment": observed/(number_of_tasks*k),
        "enrichment": observed/null.mean(),
        "p": empirical_upper_tail_p_value((null >= observed).sum(), len(null)),
    }

def block_counts(similarity, same_block, block_of, k):
    # per block, the neighbour slots of its tasks that fall in the same block
    neighbours = top_k(similarity, np.eye(len(similarity), dtype = bool), k)
    tasks = np.arange(len(similarity))
    within = same_block[tasks[:, None], neighbours].sum(axis = 1)

    return (
        pd.DataFrame({"block": block_of, "within_block_neighbours": within})
        .groupby("block", sort = False)
        .agg(
            tasks = ("block", "size"),
            within_block_neighbours = ("within_block_neighbours", "sum"),
        )
        .reset_index()
    )

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--brain_embeddings",
                        required = True)
    parser.add_argument("--models",
                        nargs = "+",
                        required = True)
    parser.add_argument("--model_embeddings",
                        nargs = "+",
                        required = True)
    parser.add_argument("--alignment_summary",
                        required = True)
    parser.add_argument("--number_of_neighbours",
                        type = int,
                        required = True)
    parser.add_argument("--block_tasks",
                        nargs = "+",
                        required = True,
                        help = "Tasks of the blocks of related tasks, as block:task; the other tasks form a block each")
    parser.add_argument("--shapes_tasks",
                        nargs = "+",
                        required = True)
    parser.add_argument("--similarity_types",
                        nargs = "+",
                        required = True)
    parser.add_argument("--number_of_relabellings",
                        type = int,
                        required = True)
    parser.add_argument("--random_seed",
                        type = int,
                        required = True)
    parser.add_argument("--model_level",
                        required = True)
    parser.add_argument("--summary",
                        required = True)
    parser.add_argument("--block_neighbours",
                        required = True)
    args = parser.parse_args()

    # load the similarity matrices of the brain and of every model on all tasks
    units, matrices = similarity_matrices(
        args.brain_embeddings,
        args.models,
        args.model_embeddings,
        args.similarity_types,
    )
    block_of_task = dict(entry.split(":")[::-1] for entry in args.block_tasks)
    k = args.number_of_neighbours
    tests = []
    blocks = []

    # the tests on all tasks and without the Shapes tasks
    for task_set, excluded_tasks in {
        "all tasks": [],
        "without shapes": args.shapes_tasks,
    }.items():
        kept = np.flatnonzero(~np.isin(units, excluded_tasks))
        block_of = np.array([block_of_task.get(task, task) for task in units[kept]])
        same_block = block_of[:, None] == block_of[None, :]
        permutations = np.vstack(
            [
                np.arange(len(kept)),
                draw_permutations(
                    len(kept),
                    args.number_of_relabellings,
                    args.random_seed,
                ),
            ]
        )

        for similarity_type in args.similarity_types:
            brain = matrices[similarity_type, "brain"][np.ix_(kept, kept)]
            blocks.append(
                block_counts(brain, same_block, block_of, k).assign(
                    task_set = task_set,
                    similarity_type = similarity_type,
                    source = "brain",
                )
            )

            for model in args.models:
                model_similarity = matrices[similarity_type, model][np.ix_(kept, kept)]
                blocks.append(
                    block_counts(model_similarity, same_block, block_of, k).assign(
                        task_set = task_set,
                        similarity_type = similarity_type,
                        source = model,
                    )
                )

                # every candidate: all shared neighbours, same-block pairs and the others
                shared, same = shared_neighbours(
                    brain,
                    model_similarity,
                    same_block,
                    np.eye(len(kept), dtype = bool),
                    k,
                    permutations,
                )

                for pairs, counts in {
                    "all": shared,
                    "same block": same,
                    "other": shared - same,
                }.items():
                    tests.append(
                        {
                            "task_set": task_set,
                            "test": "all candidates",
                            "pairs": pairs,
                            "similarity_type": similarity_type,
                            "model": model,
                            "number_of_tasks": len(kept),
                            **test_row(counts[0], counts[1:], len(kept), k),
                        }
                    )

                # each task's own block excluded from its candidates, in both spaces
                shared, _ = shared_neighbours(
                    brain,
                    model_similarity,
                    same_block,
                    same_block,
                    k,
                    permutations,
                )
                tests.append(
                    {
                        "task_set": task_set,
                        "test": "own block excluded",
                        "pairs": "all",
                        "similarity_type": similarity_type,
                        "model": model,
                        "number_of_tasks": len(kept),
                        **test_row(shared[0], shared[1:], len(kept), k),
                    }
                )

    keys = ["task_set", "test", "pairs", "similarity_type"]
    model_level = pd.DataFrame(tests)
    model_level["q"] = model_level.groupby(keys)["p"].transform(benjamini_hochberg)

    # the test on all tasks and candidates must reproduce the pipeline's p-values
    published_rows = model_level[
        (model_level["task_set"] == "all tasks")
        & (model_level["test"] == "all candidates")
        & (model_level["pairs"] == "all")
    ]

    for similarity_type, group in published_rows.groupby("similarity_type"):
        published, _ = model_level_significance(
            [model_key(model, "language") for model in group["model"]],
            args.alignment_summary,
            DATASET,
            similarity_type,
            k,
        )
        difference = np.abs(group["p"].to_numpy() - published).max()

        if difference > PUBLISHED_TOLERANCE:
            raise ValueError(
                f"{DATASET} {similarity_type}: recomputed nearest-neighbour p-values "
                f"differ from the published ones by up to {difference}"
            )

    # save the model-level tests, their summary over the models and the block counts
    summary = summarise_model_level(
        model_level,
        keys + ["number_of_tasks"],
        ["shared", "null_mean_shared", "enrichment"],
    )
    block_neighbours = pd.concat(blocks, ignore_index = True)[
        [
            "task_set",
            "similarity_type",
            "source",
            "block",
            "tasks",
            "within_block_neighbours",
        ]
    ]

    for path, table in {
        args.model_level: model_level,
        args.summary: summary,
        args.block_neighbours: block_neighbours,
    }.items():
        table.to_csv(path, sep = "\t", index = False, float_format = "%.6g")

if __name__ == "__main__":
    main()
