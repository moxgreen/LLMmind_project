# written with AI assistance: Claude Code, Claude Opus 5.5 (claude-opus-5-5)
# last AI edit: 2026-12-15, see docs/changelog/developers/ for details
import argparse

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from libraries.visualisation_utils import FIGURE_DPI, NEUTRAL_COLOUR

# one Okabe-Ito colour per Shapes task (colour-blind safe); the other tasks are grey
SHAPES_COLOURS = {"shapesphysical": "#D55E00", "shapessocial": "#0072B2"}
# the table columns of each Shapes task in the parcel profile
SHAPES_COLUMNS = {"shapesphysical": "physical", "shapessocial": "social"}
# the left hemisphere is parcels 1-100, the right one 101-200
HEMISPHERE_BORDER = 100.5
WINDOW_TITLES = {"whole_scan": "whole scan", "story_window": "story window"}

def mark_hemispheres(ax, n_parcels):
    # a dashed line between the hemispheres, and their names above the panel
    ax.axvline(
        HEMISPHERE_BORDER,
        color = NEUTRAL_COLOUR,
        linestyle = "--",
        linewidth = 0.8,
    )
    ax.text(
        0.25,
        1.01,
        f"LH (1-{n_parcels//2})",
        transform = ax.transAxes,
        ha = "center",
    )
    ax.text(
        0.75,
        1.01,
        f"RH ({n_parcels//2 + 1}-{n_parcels})",
        transform = ax.transAxes,
        ha = "center",
    )

def plot_profile(parcels, window, path):
    # (A) each Shapes task against the mean +/- 1 SD of the other 16, (B) the difference,
    # (C) the z-score, parcel by parcel
    x = parcels["parcel_idx"]
    fig, axes = plt.subplots(
        3,
        1,
        figsize = (14, 11),
        sharex = True,
        layout = "constrained",
    )
    mean, sd = parcels["other16_mean"], parcels["other16_sd"]
    axes[0].fill_between(
        x,
        mean - sd,
        mean + sd,
        color = NEUTRAL_COLOUR,
        alpha = 0.25,
        label = "Other 16 (+/- 1 SD)",
    )
    axes[0].plot(x, mean, color = NEUTRAL_COLOUR, label = "Other 16 mean")

    for task, colour in SHAPES_COLOURS.items():
        column = SHAPES_COLUMNS[task]
        axes[0].plot(x, parcels[task], color = colour, linewidth = 1, label = task)
        axes[1].plot(x, parcels[f"diff_{column}"], color = colour, linewidth = 1)
        axes[2].plot(x, parcels[f"z_{column}"], color = colour, linewidth = 1)

    axes[1].axhline(0, color = "black", linewidth = 0.8)

    for level in [-2, 2]:
        axes[2].axhline(level, color = "black", linewidth = 0.8, linestyle = ":")

    titles = [
        "A. Parcel-wise ISC profile (Shapes vs mean +/- 1 SD of the other 16 stories)",
        "B. Parcel-wise difference (Shapes - mean of the other 16 stories)",
        "C. Parcel-wise standardised deviation (z-score vs the other 16 stories)",
    ]

    for ax, title, label in zip(axes, titles, ["ISC", "Delta ISC", "z-score"]):
        ax.set_title(title, loc = "left", pad = 18)
        ax.set_ylabel(label)
        mark_hemispheres(ax, len(parcels))

    fig.legend(
        *axes[0].get_legend_handles_labels(),
        loc = "outside lower center",
        ncols = 4,
    )
    axes[2].set_xlabel("Schaefer 200 parcel index")
    axes[2].set_xlim(0.5, len(parcels) + 0.5)
    fig.suptitle(
        "Narratives parcel-wise ISC profile comparison (Schaefer 200, "
        f"{WINDOW_TITLES[window]})"
    )
    fig.savefig(path, dpi = FIGURE_DPI, bbox_inches = "tight")
    plt.close(fig)

def plot_alignment(parcels, stories, window, path):
    # (A) the parcel ISC of each Shapes task against the mean of the other 16, (B) the
    # Pearson r of every task with the leave-one-out non-Shapes mean
    fig, axes = plt.subplots(1, 2, figsize = (14, 6.5), layout = "constrained")
    reference = parcels["other16_mean"]
    limits = [
        min(reference.min(), parcels[list(SHAPES_COLOURS)].min().min()),
        max(reference.max(), parcels[list(SHAPES_COLOURS)].max().max()),
    ]
    axes[0].plot(
        limits,
        limits,
        color = NEUTRAL_COLOUR,
        linestyle = "--",
        linewidth = 0.8,
    )

    for task, colour in SHAPES_COLOURS.items():
        r = np.corrcoef(reference, parcels[task])[0, 1]
        slope, intercept = np.polyfit(reference, parcels[task], 1)
        axes[0].scatter(
            reference,
            parcels[task],
            s = 12,
            color = colour,
            alpha = 0.7,
            label = f"{task}: r={r:.3f}, slope={slope:.2f}",
        )
        axes[0].plot(limits, intercept + slope*np.array(limits), color = colour)

    axes[0].set_title(
        "A. Parcel ISC: Shapes vs mean of the other 16 stories",
        loc = "left",
    )
    axes[0].set_xlabel("Mean ISC (other 16 stories)")
    axes[0].set_ylabel("Shapes parcel ISC")
    axes[0].legend(loc = "upper left")

    colours = [
        SHAPES_COLOURS.get(story, NEUTRAL_COLOUR)
        for story in stories["story"]
    ]
    axes[1].barh(stories["story"], stories["r_vs_loo_nonshapes"], color = colours)
    axes[1].invert_yaxis()
    axes[1].set_title(
        "B. Spatial correlation (Pearson r) with the non-Shapes mean",
        loc = "left",
    )
    axes[1].set_xlabel("Pearson r across 200 parcels")
    axes[1].set_xlim(0, 1)
    fig.suptitle(
        "Spatial profile alignment: Shapes vs all 18 Narratives stories "
        f"({WINDOW_TITLES[window]})"
    )
    fig.savefig(path, dpi = FIGURE_DPI, bbox_inches = "tight")
    plt.close(fig)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--parcel_profile",
                        required = True)
    parser.add_argument("--story_profiles",
                        required = True)
    parser.add_argument("--window",
                        choices = list(WINDOW_TITLES),
                        required = True)
    parser.add_argument("--profile_plot",
                        required = True)
    parser.add_argument("--alignment_plot",
                        required = True)
    args = parser.parse_args()

    # load the tables of the ISC-profile rule
    parcels = pd.read_csv(args.parcel_profile, sep = "\t")
    stories = pd.read_csv(args.story_profiles, sep = "\t")

    # draw the two figures
    plot_profile(parcels, args.window, args.profile_plot)
    plot_alignment(parcels, stories, args.window, args.alignment_plot)

if __name__ == "__main__":
    main()
