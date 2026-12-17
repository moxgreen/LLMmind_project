# written with AI assistance: Claude Code, Claude Opus 5.5 (claude-opus-5-5)
# last AI edit: 2026-12-17, see docs/changelog/developers/ for details
import argparse

import numpy as np
import pandas as pd

from libraries.manage_model_metadata import parse_model_parameters, sort_models
from libraries.visualisation_utils import (
    ALIGNMENT_ENRICHMENT_LABEL,
    ANNOTATION_FONT_SIZE,
    BRAIN_MODEL_ALIGNMENT_ENRICHMENT,
    ENRICHMENT_NULL_LABEL,
    MODEL_LEVEL,
    NEUTRAL_COLOUR,
    add_null_line,
    create_model_figure,
    data_fitted_ylim,
    plot_title,
    save_figure,
    style_model_axes,
)

DATASET = "narratives"
ALL_UNITS = "without none"
WITHOUT_SHAPES = "without shapes"
CHANGE_COLOUR = "red"
# fraction of the data range added above the data for the change labels
CHANGE_LABEL_ROOM = 0.15

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model_level_nearest_neighbours",
                        required = True)
    parser.add_argument("--model_parameters",
                        nargs = "+",
                        required = True,
                        help = "model=parameters_millions per language model")
    parser.add_argument("--similarity_type",
                        required = True)
    parser.add_argument("--number_of_neighbours",
                        type = int,
                        required = True)
    parser.add_argument("--plot",
                        required = True)
    args = parser.parse_args()

    # load the enrichments of one similarity type, one row per model and check
    table = pd.read_csv(args.model_level_nearest_neighbours, sep = "\t")
    table = table[table["similarity_type"] == args.similarity_type]
    parameters = parse_model_parameters(args.model_parameters)
    all_units, without_shapes = (
        sort_models(
            table[table["check"] == check].assign(stimuli_type = "language"),
            parameters,
        )
        for check in [ALL_UNITS, WITHOUT_SHAPES]
    )

    if all_units["model"].tolist() != without_shapes["model"].tolist():
        raise ValueError("The two checks do not cover the same models")

    # plot both enrichments, an arrow per model from all units to without Shapes
    fig, ax = create_model_figure()
    x = np.arange(len(all_units))

    for check, marker_face, label in [
        (all_units, "white", f"All {all_units['units'].iloc[0]} tasks"),
        (
            without_shapes,
            NEUTRAL_COLOUR,
            f"Without the Shapes tasks ({without_shapes['units'].iloc[0]} tasks)",
        ),
    ]:
        ax.plot(
            x,
            check["enrichment"],
            color = NEUTRAL_COLOUR,
            marker = "o",
            markerfacecolor = marker_face,
            label = label,
        )

    for position, start, end in zip(
        x,
        all_units["enrichment"],
        without_shapes["enrichment"],
    ):
        ax.annotate(
            "",
            xy = (position, end),
            xytext = (position, start),
            arrowprops = {
                "arrowstyle": "->",
                "color": NEUTRAL_COLOUR,
                "shrinkA": 3,
                "shrinkB": 3,
            },
        )
        # the change in enrichment, centred above the higher of the two points, where it
        # does not overlap the labels of the neighbouring models
        ax.annotate(
            f"{end - start:+.2f}".replace("-", "−"),
            xy = (position, max(start, end)),
            xytext = (0, 4),
            textcoords = "offset points",
            ha = "center",
            va = "bottom",
            color = CHANGE_COLOUR,
            fontsize = ANNOTATION_FONT_SIZE,
        )

    # y-limits fitted to the data, with room on top for the change labels
    add_null_line(ax, 1.0, ENRICHMENT_NULL_LABEL)
    bottom, top = data_fitted_ylim(
        np.concatenate([all_units["enrichment"], without_shapes["enrichment"], [1.0]])
    )
    ax.set_ylim(bottom, top + CHANGE_LABEL_ROOM*(top - bottom))
    # the asterisks are the model-level p- and q-values of the test without Shapes
    style_model_axes(
        ax,
        without_shapes["model"].tolist(),
        without_shapes["stimuli_type"].tolist(),
        plot_title(
            MODEL_LEVEL,
            f"{BRAIN_MODEL_ALIGNMENT_ENRICHMENT} with and without the Shapes tasks",
            DATASET,
            args.similarity_type,
            args.number_of_neighbours,
        ) + "\nasterisks: test without the Shapes tasks",
        ALIGNMENT_ENRICHMENT_LABEL,
        without_shapes["p"].to_numpy(),
        without_shapes["q"].to_numpy(),
        [],
    )

    # save the plot as png and pdf files
    save_figure(fig, args.plot)

if __name__ == "__main__":
    main()
