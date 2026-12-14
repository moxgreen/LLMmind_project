# written with AI assistance: Claude Code, Claude Opus 5.5 (claude-opus-5-5)
# last AI edit: 2026-12-14, see docs/changelog/developers/ for details
import argparse
from itertools import product

import numpy as np
import pandas as pd
from scipy.stats import rankdata

from libraries.relabelled_rsa import similarity_matrices, to_square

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
    parser.add_argument("--tasks",
                        nargs = "+",
                        required = True,
                        help = "every task once, in the order of the table and the plots")
    parser.add_argument("--similarity_types",
                        nargs = "+",
                        required = True)
    parser.add_argument("--similarity_ranks",
                        required = True)
    args = parser.parse_args()

    # load the matrices and put the tasks in the requested order
    units, matrices = similarity_matrices(
        args.brain_embeddings,
        args.models,
        args.model_embeddings,
        args.similarity_types,
    )

    if sorted(args.tasks) != sorted(units):
        raise ValueError(f"--tasks must list each of the {len(units)} tasks once")

    order = [list(units).index(task) for task in args.tasks]
    rows, columns = np.triu_indices(len(units), k = 1)
    results = []

    # rank each pair among all pairs of its source, tied pairs sharing the mean position,
    # and rescale the ranks from 1 to the number of pairs onto 0-100
    for similarity_type, source in product(
        args.similarity_types,
        ["brain"] + args.models,
    ):
        matrix = matrices[similarity_type, source][np.ix_(order, order)]
        ranks = rankdata(matrix[rows, columns])
        percentile = to_square(
            100*(ranks - 1)/(len(ranks) - 1),
            len(units),
            rows,
            columns,
        )

        for (first, task), (second, other_task) in product(
            enumerate(args.tasks),
            enumerate(args.tasks),
        ):
            if first != second:
                results.append(
                    {
                        "similarity_type": similarity_type,
                        "source": source,
                        "task": task,
                        "other_task": other_task,
                        "percentile_rank": percentile[first, second],
                    }
                )

    # save the table
    pd.DataFrame(results).to_csv(
        args.similarity_ranks,
        sep = "\t",
        index = False,
        float_format = "%.6g",
    )

if __name__ == "__main__":
    main()
