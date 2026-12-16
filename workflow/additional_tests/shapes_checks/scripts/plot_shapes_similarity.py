# written with AI assistance: Claude Code, Claude Opus 5.5 (claude-opus-5-5)
# last AI edit: 2026-12-16, see docs/changelog/developers/ for details
import argparse

from matplotlib.colors import to_rgb
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from libraries.manage_model_metadata import (
    model_family,
    model_sort_key,
    parse_model_parameters,
)
from libraries.visualisation_utils import (
    CONCEPT_LEVEL,
    FULL_WIDTH,
    MM_PER_INCH,
    SEQUENTIAL_COLOURMAP,
    plot_title,
    save_figure,
)

DATASET = "narratives"
BRAIN = "brain"
BRAIN_COLOUR = "black"
MODEL_REFERENCE_COLOUR = "#595959"

# one Okabe-Ito colour per language-model family (colour-blind safe); the brain is black
FAMILY_COLOURS = {
    "bloom": "#E69F00",
    "gemma": "#56B4E9",
    "gemma2": "#009E73",
    "gemma3": "#0072B2",
    "gemma3n": "#F0E442",
    "gemma4": "#D55E00",
    "openllama": "#CC79A7",
}

# the models of a family run from the family colour mixed with white (smallest model) to
# the family colour mixed with black (largest model)
LIGHTEST_SHADE = 0.35
DARKEST_SHADE = 0.45

RANK_LABEL = "Similarity percentile rank\namong all task pairs (0-100)"
QUANTITY = (
    "brain and model similarity percentile rank of the Shapes tasks to the other tasks"
)
HEATMAP_QUANTITY = "brain and model similarity percentile rank of every pair of tasks"
OTHER_TASK_LABEL = "Other Narratives task"

# the heatmaps: panels per row, and the colour of the diagonal (a task with itself)
HEATMAP_COLUMNS = 5
# columns of the legend of the line plot, which has one entry per model
LEGEND_COLUMNS = 6
DIAGONAL_COLOUR = "lightgrey"

def shade(colour, position):
    # position 0 gives the lightest shade, 1 the darkest
    rgb = np.array(to_rgb(colour))
    mix = LIGHTEST_SHADE - position*(LIGHTEST_SHADE + DARKEST_SHADE)

    if mix > 0:
        return rgb + (1 - rgb)*mix

    return rgb*(1 + mix)

def model_colours(models):
    # models in family and size order, so each family's shades darken with size
    colours = {}

    for family in dict.fromkeys(model_family(model) for model in models):
        members = [model for model in models if model_family(model) == family]

        for number, model in enumerate(members):
            position = number/(len(members) - 1) if len(members) > 1 else 0.5
            colours[model] = shade(FAMILY_COLOURS[family], position)

    return colours

def plot_heatmaps(ranks, sources, tasks, shapes_tasks, similarity_type, path):
    # one panel per source: the 18 x 18 matrix of pair ranks, the Shapes rows and columns
    # framed by white lines. With 25 panels this figure is for the screen, not for print,
    # so its size follows the number of panels
    table = ranks.set_index(["source", "task", "other_task"])["percentile_rank"]
    rows = int(np.ceil(len(sources)/HEATMAP_COLUMNS))
    fig, axes = plt.subplots(
        rows,
        HEATMAP_COLUMNS,
        figsize = (3.4*HEATMAP_COLUMNS, 3.4*rows),
        sharex = True,
        sharey = True,
        layout = "constrained",
    )
    colourmap = plt.get_cmap(SEQUENTIAL_COLOURMAP).copy()
    colourmap.set_bad(DIAGONAL_COLOUR)
    positions = np.arange(len(tasks))
    shapes_positions = [tasks.index(task) for task in shapes_tasks]
    edges = [min(shapes_positions) - 0.5, max(shapes_positions) + 0.5]

    for ax, source in zip(axes.flat, sources):
        matrix = np.array(
            [
                [
                    np.nan if task == other_task else table[source, task, other_task]
                    for other_task in tasks
                ]
                for task in tasks
            ]
        )
        image = ax.imshow(matrix, vmin = 0, vmax = 100, cmap = colourmap)

        for edge in edges:
            ax.axhline(edge, color = "white", linewidth = 1)
            ax.axvline(edge, color = "white", linewidth = 1)

        ax.set_title(source)
        ax.set_xticks(positions)
        ax.set_xticklabels(tasks, rotation = 90)
        ax.set_yticks(positions)
        ax.set_yticklabels(tasks)

    # hide the panels left over in the last row
    for ax in axes.flat[len(sources):]:
        ax.set_visible(False)

    fig.suptitle(plot_title(CONCEPT_LEVEL, HEATMAP_QUANTITY, DATASET, similarity_type))
    colourbar = fig.colorbar(image, ax = axes, shrink = 0.5)
    colourbar.set_label(RANK_LABEL)

    # save the plot as png and pdf files
    save_figure(fig, path)

def plot_lines(ranks, models, shapes_tasks, tasks, similarity_type, path):
    # one panel per Shapes task: a line per model and for the brain, and the reference lines
    colours = model_colours(models)
    other_tasks = [task for task in tasks if task not in shapes_tasks]
    positions = np.arange(len(other_tasks))
    table = ranks.pivot_table(
        index = ["source", "task"],
        columns = "other_task",
        values = "percentile_rank",
    )

    # the reference of each other task: the mean of its ranks with the 15 other
    # non-Shapes tasks, per source
    reference = (
        table.loc[(slice(None), other_tasks), other_tasks]
        .sum(axis = 1, skipna = True)
        .div(len(other_tasks) - 1)
        .unstack("task")[other_tasks]
    )
    fig, axes = plt.subplots(
        1,
        len(shapes_tasks),
        figsize = (FULL_WIDTH, 100/MM_PER_INCH),
        sharey = True,
        layout = "constrained",
    )

    for ax, shapes_task in zip(axes, shapes_tasks):
        rank = table.xs(shapes_task, level = "task")[other_tasks]

        for model in models:
            ax.plot(
                positions,
                rank.loc[model],
                color = colours[model],
                linewidth = 0.6,
                label = model,
            )

        ax.plot(
            positions,
            rank.loc[BRAIN],
            color = BRAIN_COLOUR,
            linewidth = 1.6,
            label = BRAIN,
        )
        ax.plot(
            positions,
            reference.loc[models].mean(),
            color = MODEL_REFERENCE_COLOUR,
            linestyle = "--",
            linewidth = 1.2,
            label = "reference, mean over models",
        )
        ax.plot(
            positions,
            reference.loc[BRAIN],
            color = BRAIN_COLOUR,
            linestyle = ":",
            linewidth = 1.2,
            label = "reference, brain",
        )
        ax.set_xticks(positions)
        ax.set_xticklabels(other_tasks, rotation = 90)
        ax.set_ylim(0, 100)
        ax.set_xlabel(OTHER_TASK_LABEL)
        ax.set_title(shapes_task)

    axes[0].set_ylabel(RANK_LABEL)
    # one entry per model: the legend goes below the panels, in LEGEND_COLUMNS columns
    fig.legend(
        *axes[-1].get_legend_handles_labels(),
        loc = "outside lower center",
        ncols = LEGEND_COLUMNS,
        frameon = False,
    )
    fig.suptitle(plot_title(CONCEPT_LEVEL, QUANTITY, DATASET, similarity_type))

    # save the plot as png and pdf files
    save_figure(fig, path)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--similarity_ranks",
                        required = True)
    parser.add_argument("--model_parameters",
                        nargs = "+",
                        required = True,
                        help = "model=parameters_millions per language model")
    parser.add_argument("--shapes_tasks",
                        nargs = "+",
                        required = True)
    parser.add_argument("--similarity_type",
                        required = True)
    parser.add_argument("--heatmap",
                        required = True)
    parser.add_argument("--lineplot",
                        required = True)
    args = parser.parse_args()

    # load the ranks of one similarity type; tasks keep the order of the table
    ranks = pd.read_csv(args.similarity_ranks, sep = "\t")
    ranks = ranks[ranks["similarity_type"] == args.similarity_type]
    parameters = parse_model_parameters(args.model_parameters)
    models = sorted(
        (source for source in ranks["source"].unique() if source != BRAIN),
        key = lambda model: model_sort_key(model, "language", parameters),
    )
    tasks = list(ranks["task"].unique())

    plot_heatmaps(
        ranks,
        [BRAIN] + models,
        tasks,
        args.shapes_tasks,
        args.similarity_type,
        args.heatmap,
    )
    plot_lines(
        ranks,
        models,
        args.shapes_tasks,
        tasks,
        args.similarity_type,
        args.lineplot,
    )

if __name__ == "__main__":
    main()
