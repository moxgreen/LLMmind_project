# written with AI assistance: Claude Code, Claude Opus 5.5 (claude-opus-5-5)
# last AI edit: 2026-12-11, see docs/changelog/developers/ for details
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
    FIGURE_DPI,
    SEQUENTIAL_COLOURMAP,
    plot_title,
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

RANK_LABEL = "Similarity percentile rank among all task pairs (0-100)"
QUANTITY = (
    "brain and model similarity percentile rank of the Shapes tasks to the other tasks"
)
OTHER_TASK_LABEL = "Other Narratives task"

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

def short_name(shapes_unit):
    return shapes_unit.removeprefix("shapes")

def plot_heatmap(ranks, sources, shapes_units, units, similarity_type, path):
    # one row per source and Shapes unit, one column per other unit
    table = ranks.set_index(["source", "shapes_unit", "unit"])["percentile_rank"]
    row_keys = [
        (source, shapes_unit)
        for source in sources
        for shapes_unit in shapes_units
    ]
    matrix = np.array(
        [
            [table[source, shapes_unit, unit] for unit in units]
            for source, shapes_unit in row_keys
        ]
    )
    fig, ax = plt.subplots(figsize = (0.45*len(units) + 4, 0.22*len(row_keys) + 3))
    image = ax.imshow(
        matrix,
        vmin = 0,
        vmax = 100,
        cmap = SEQUENTIAL_COLOURMAP,
        aspect = "auto",
    )

    # white lines between sources, a thicker one under the brain
    for number in range(1, len(sources)):
        ax.axhline(
            number*len(shapes_units) - 0.5,
            color = "white",
            linewidth = 2.5 if number == 1 else 0.8,
        )

    ax.set_xticks(np.arange(len(units)))
    ax.set_xticklabels(units, rotation = 90)
    ax.set_yticks(np.arange(len(row_keys)))
    ax.set_yticklabels(
        [f"{source}, {short_name(shapes_unit)}" for source, shapes_unit in row_keys],
        fontsize = 7,
    )
    ax.set_xlabel(OTHER_TASK_LABEL)
    ax.set_title(
        plot_title(
            CONCEPT_LEVEL,
            f"heatmap of the {QUANTITY}",
            DATASET,
            similarity_type,
        )
    )
    colourbar = fig.colorbar(image, ax = ax, fraction = 0.046, pad = 0.04)
    colourbar.set_label(RANK_LABEL)

    # save the plot as a png file
    fig.savefig(path, dpi = FIGURE_DPI, bbox_inches = "tight")
    plt.close(fig)

def plot_lines(ranks, models, shapes_units, units, similarity_type, path):
    # one panel per Shapes unit: a line per model and for the brain, and the reference lines
    colours = model_colours(models)
    positions = np.arange(len(units))
    fig, axes = plt.subplots(
        1,
        len(shapes_units),
        figsize = (7*len(shapes_units) + 3, 6),
        sharey = True,
    )

    for ax, shapes_unit in zip(axes, shapes_units):
        values = ranks[ranks["shapes_unit"] == shapes_unit].pivot(
            index = "source",
            columns = "unit",
        )
        rank = values["percentile_rank"][units]
        reference = values["reference_percentile_rank"][units]

        for model in models:
            ax.plot(
                positions,
                rank.loc[model],
                color = colours[model],
                linewidth = 1.2,
                label = model,
            )

        ax.plot(
            positions,
            rank.loc[BRAIN],
            color = BRAIN_COLOUR,
            linewidth = 2.8,
            label = BRAIN,
        )
        ax.plot(
            positions,
            reference.loc[models].mean(),
            color = MODEL_REFERENCE_COLOUR,
            linestyle = "--",
            linewidth = 2,
            label = "reference, mean over models",
        )
        ax.plot(
            positions,
            reference.loc[BRAIN],
            color = BRAIN_COLOUR,
            linestyle = ":",
            linewidth = 2,
            label = "reference, brain",
        )
        ax.set_xticks(positions)
        ax.set_xticklabels(units, rotation = 90)
        ax.set_ylim(0, 100)
        ax.set_xlabel(OTHER_TASK_LABEL)
        ax.set_title(shapes_unit)

    axes[0].set_ylabel(RANK_LABEL)
    axes[-1].legend(loc = "center left", bbox_to_anchor = (1.02, 0.5), fontsize = 7)
    fig.suptitle(plot_title(CONCEPT_LEVEL, QUANTITY, DATASET, similarity_type))

    # save the plot as a png file
    fig.savefig(path, dpi = FIGURE_DPI, bbox_inches = "tight")
    plt.close(fig)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--shapes_similarity_ranks",
                        required = True)
    parser.add_argument("--model_parameters",
                        nargs = "+",
                        required = True,
                        help = "model=parameters_millions per language model")
    parser.add_argument("--similarity_type",
                        required = True)
    parser.add_argument("--heatmap",
                        required = True)
    parser.add_argument("--lineplot",
                        required = True)
    args = parser.parse_args()

    # load the ranks of one similarity type; units keep the block order of the table
    ranks = pd.read_csv(args.shapes_similarity_ranks, sep = "\t")
    ranks = ranks[ranks["similarity_type"] == args.similarity_type]
    parameters = parse_model_parameters(args.model_parameters)
    models = sorted(
        (source for source in ranks["source"].unique() if source != BRAIN),
        key = lambda model: model_sort_key(model, "language", parameters),
    )
    shapes_units = list(ranks["shapes_unit"].unique())
    units = list(ranks["unit"].unique())

    plot_heatmap(
        ranks,
        [BRAIN] + models,
        shapes_units,
        units,
        args.similarity_type,
        args.heatmap,
    )
    plot_lines(
        ranks,
        models,
        shapes_units,
        units,
        args.similarity_type,
        args.lineplot,
    )

if __name__ == "__main__":
    main()
