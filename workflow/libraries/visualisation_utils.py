# edited with AI assistance: Claude Code, Claude Opus 5.5 (claude-opus-5-5)
# last AI edit: 2026-12-17, see docs/changelog/developers/ for details
import colorsys
import hashlib
from pathlib import Path

from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib.transforms import Bbox, ScaledTranslation
import matplotlib.pyplot as plt
import numpy as np

from libraries.manage_model_metadata import model_family

# printed size of the figures: the artwork widths of the journal (Elsevier: single column
# 90 mm, one and a half columns 140 mm, full width 190 mm), the text width of the manuscript
# (A4 with 2.5-cm margins) and the font sizes. Every figure is drawn at the size it is
# printed, so its text prints at FONT_SIZE, and the text drawn at the data (significance
# asterisks, value labels) at ANNOTATION_FONT_SIZE
MM_PER_INCH = 25.4
SINGLE_COLUMN_WIDTH = 90/MM_PER_INCH
ONE_AND_A_HALF_COLUMN_WIDTH = 140/MM_PER_INCH
FULL_WIDTH = 190/MM_PER_INCH
TEXT_WIDTH = 160/MM_PER_INCH
FONT_SIZE = 7
ANNOTATION_FONT_SIZE = 4
LINE_WIDTH = 0.8
MARKER_SIZE = 3.5

# applied on import, so every script that imports this module draws in the same style;
# PDF fonts stay text (Type 42), as the journal asks for vector artwork
plt.rcParams.update(
    {
        "font.size": FONT_SIZE, 
        "axes.titlesize": FONT_SIZE, 
        "axes.labelsize": FONT_SIZE, 
        "xtick.labelsize": FONT_SIZE, 
        "ytick.labelsize": FONT_SIZE, 
        "legend.fontsize": FONT_SIZE, 
        "figure.titlesize": FONT_SIZE, 
        "lines.linewidth": LINE_WIDTH, 
        "lines.markersize": MARKER_SIZE, 
        "axes.linewidth": 0.6, 
        "xtick.major.width": 0.6, 
        "ytick.major.width": 0.6, 
        "xtick.major.size": 2.5, 
        "ytick.major.size": 2.5, 
        "errorbar.capsize": 1.5, 
        "pdf.fonttype": 42, 
    }
)

# room above the axes for the two rows of family names
TITLE_PAD = 2.5*FONT_SIZE + 4
FIGURE_DPI = 300

def significance_label(q_value):
    if q_value < 0.001:
        return "***"

    if q_value < 0.01:
        return "**"

    if q_value < 0.05:
        return "*"

    return ""

# stimulus-type colour code: darkened Okabe-Ito vermillion and bluish green. The usual orange/green
# pair collapses under protanopia; this one stays apart for protan, deutan and tritan readers, and
# both reach >= 5:1 contrast on white, so they also work as text colours for the model names.
# Markers differ in shape too, and every label names the stimulus type, so colour is never the
# only cue
STIMULI_TYPE_COLOURS = {
    "language": "#A84800", 
    "vision": "#007A5A", 
}
STIMULI_TYPE_MARKERS = {
    "language": "o", 
    "vision": "s", 
}
# neutral ink for everything that is not a stimulus type: connecting lines, separators
NEUTRAL_COLOUR = "#595959"
# viridis is perceptually uniform and readable under every common colour-vision deficiency
SEQUENTIAL_COLOURMAP = "viridis"

# asterisks for the uncorrected empirical p-value and for the Benjamini-Hochberg q-value. Blue, not
# red: red and black look alike under protanopia. The two rows also differ in position
P_VALUE_SIGNIFICANCE_COLOUR = "black"
Q_VALUE_SIGNIFICANCE_COLOUR = "#0072B2"
SIGNIFICANCE_ROW_OFFSET_POINTS = ANNOTATION_FONT_SIZE

# extra distance between the x-axis and the model names, leaving room for the two asterisk rows
SIGNIFICANCE_TICK_LABEL_PAD_POINTS = 5 + 2*SIGNIFICANCE_ROW_OFFSET_POINTS

def annotate_significance(ax, x_positions, p_values, q_values):
    """
    Draw each model's model-level significance as two rows of asterisks just
    below the x-axis, above the model name: the uncorrected empirical p-value
    (upper row) and the Benjamini-Hochberg q-value (lower row). The rows keep
    fixed heights, so the q-value row does not shift when the p-value row is
    empty. Keeping them out of the axes leaves the plot area free for the
    legend.
    """
    ax.tick_params(axis = "x", pad = SIGNIFICANCE_TICK_LABEL_PAD_POINTS)

    for x_position, p_value, q_value in zip(x_positions, p_values, q_values):
        for row, (value, colour) in enumerate(
            [
                (p_value, P_VALUE_SIGNIFICANCE_COLOUR), 
                (q_value, Q_VALUE_SIGNIFICANCE_COLOUR)
            ]
        ):
            significance = significance_label(value)

            if significance:
                ax.annotate(
                    significance, 
                    xy = (x_position, 0.0,), 
                    xycoords = ax.get_xaxis_transform(), 
                    xytext = (0, -2 - row*SIGNIFICANCE_ROW_OFFSET_POINTS), 
                    textcoords = "offset points", 
                    ha = "center", 
                    va = "top", 
                    color = colour, 
                    fontsize = ANNOTATION_FONT_SIZE, 
                    annotation_clip = False
                )

def significance_legend_handles():
    return [
        Line2D(
            [], 
            [], 
            linestyle = "none", 
            marker = "$*$", 
            markersize = 5, 
            color = P_VALUE_SIGNIFICANCE_COLOUR, 
            label = "Model-level empirical p-value (* <0.05, ** <0.01, *** <0.001)"
        ), 
        Line2D(
            [], 
            [], 
            linestyle = "none", 
            marker = "$*$", 
            markersize = 5, 
            color = Q_VALUE_SIGNIFICANCE_COLOUR, 
            label = (
                "Model-level Benjamini-Hochberg q-value "
                "(* <0.05, ** <0.01, *** <0.001)"
            )
        ), 
    ]

# titles and axis labels: every plot is titled "<level> <quantity>" with the
# analysis parameters on a second line, and every y-axis label is
# "<quantity>" or "<quantity> ± <error>"
MODEL_LEVEL = "Model-level"
CONCEPT_LEVEL = "Concept-level"
PAIRWISE_LEVEL = "Pairwise"

BRAIN_MODEL_ALIGNMENT_SCORE = "brain-model alignment score"
BRAIN_MODEL_ALIGNMENT_ENRICHMENT = "brain-model alignment enrichment"
BRAIN_MODEL_SPEARMAN_ALIGNMENT = "brain-model Spearman alignment"
PAIRWISE_ALIGNMENT_SCORE = "model-model and brain-model alignment score"
PAIRWISE_EMPIRICAL_P_VALUE = "model-model and brain-model alignment empirical p-value"

MODEL_AXIS_LABEL = "Model"
PAIRWISE_AXIS_LABEL = "Model / brain"

ALIGNMENT_SCORE_LABEL = "Alignment score"
MEAN_ALIGNMENT_SCORE_LABEL = "Mean alignment score"
ALIGNMENT_ENRICHMENT_LABEL = "Enrichment (observed / expected)"
SPEARMAN_COEFFICIENT_LABEL = "Spearman's rank correlation"
EMPIRICAL_P_VALUE_LABEL = "-log10(empirical p-value)"

STANDARD_ERROR = "SE"
NULL_STANDARD_DEVIATION = "null SD"

def plot_title(
    level, 
    quantity, 
    dataset, 
    similarity_type = None, 
    number_of_neighbours = None, 
):
    parameters = [f"dataset: {dataset}"]

    if similarity_type is not None:
        parameters.append(f"similarity: {similarity_type}")

    if number_of_neighbours is not None:
        parameters.append(f"neighbours: {number_of_neighbours}")

    return f"{level} {quantity}\n" + ", ".join(parameters)

def y_axis_label(quantity, error = None):
    if error is None:
        return quantity

    # the error on a second line, so the label fits the height of a printed figure
    return f"{quantity}\n± {error}"

# above this many concepts the points are drawn more transparent, so overlapping points stay readable
DENSE_CONCEPT_THRESHOLD = 20

def concept_colours(concepts):
    """
    One colour per concept, fixed by the sorted concept order, so a concept
    has the same colour for every model in a plot. Up to 20 concepts use the
    tab10/tab20 palettes; beyond that, hues are spaced by the golden ratio so
    that neighbouring concepts in the order still differ clearly.
    """
    concepts = sorted(set(concepts))

    if len(concepts) <= 10:
        palette = plt.get_cmap("tab10").colors

        return {concept: palette[i] for i, concept in enumerate(concepts)}

    if len(concepts) <= 20:
        palette = plt.get_cmap("tab20").colors

        return {concept: palette[i] for i, concept in enumerate(concepts)}

    golden_ratio_conjugate = (np.sqrt(5) - 1)/2

    return {
        concept: colorsys.hsv_to_rgb((i*golden_ratio_conjugate) % 1.0, 0.75, 0.85)
        for i, concept in enumerate(concepts)
    }

def concept_point_alpha(number_of_concepts):
    return 0.85 if number_of_concepts <= DENSE_CONCEPT_THRESHOLD else 0.30

# fraction of the data range added below and above the data by data_fitted_ylim()
DATA_FITTED_Y_PADDING = 0.05

def data_fitted_ylim(values, minimum = -np.inf,):
    # y-limits fitted to the given values (error-bar ends and the null line), with padding,
    # the lower limit not below minimum
    bottom = float(np.nanmin(values))
    top = float(np.nanmax(values))
    padding = DATA_FITTED_Y_PADDING*(top - bottom)
    bottom = max(minimum, bottom - padding)

    return bottom, top + padding

# distance between the axes and the legend
LEGEND_GAP = 2/MM_PER_INCH

def add_legend(ax, handles = None,):
    # the plot's own labelled artists come first; extra handles (e.g. significance) go after them.
    # The legend is placed outside the data by save_figure(); concepts are only colour-coded,
    # never listed
    own_handles, _ = ax.get_legend_handles_labels()
    handles = own_handles + list(handles or [])

    if handles:
        ax.figure.legend(handles = handles, loc = "upper left", frameon = False)

def place_legend(fig):
    # the legend in one column to the right of the axes, if the figure then fits the text
    # width; otherwise below them, in as many columns as fit the width of the axes
    renderer = fig.canvas.get_renderer()
    to_figure = fig.transFigure.inverted()
    axes_box = Bbox.union(
        [ax.get_tightbbox(renderer) for ax in fig.axes]
    ).transformed(to_figure)
    axes_top = max(ax.get_position().y1 for ax in fig.axes)
    gap = LEGEND_GAP/fig.get_figwidth()
    legend = fig.legends[0]
    legend.set_bbox_to_anchor(
        (axes_box.x1 + gap, axes_top),
        transform = fig.transFigure,
    )

    # the tight bounding box of a figure is in inches
    if fig.get_tightbbox(renderer).width <= TEXT_WIDTH:
        return

    handles = legend.legend_handles
    labels = [text.get_text() for text in legend.texts]
    legend.remove()
    axes_width = axes_box.width*fig.get_figwidth()*fig.dpi

    for columns in range(len(handles), 0, -1):
        legend = fig.legend(
            handles = handles, 
            labels = labels, 
            loc = "upper center", 
            bbox_to_anchor = ((axes_box.x0 + axes_box.x1)/2, axes_box.y0 - gap), 
            ncols = columns, 
            frameon = False, 
        )

        if columns == 1 or legend.get_window_extent(renderer).width <= axes_width:
            return

        legend.remove()

def contrasting_text_color(image, value):
    rgba = image.cmap(image.norm(value))
    r, g, b = rgba[:3]

    # relative perceived luminance of the cell background
    luminance = 0.2126*r + 0.7152*g + 0.0722*b

    return "black" if luminance > 0.5 else "white"

# concept points and boxes of the concept-level figures
CONCEPT_POINT_SIZE = 3
JITTER_WIDTH = 0.35
BOX_WIDTH = 0.55
BOXPLOT_LINE_STYLE = {"linewidth": LINE_WIDTH}

def deterministic_jitter(label, concept):
    digest = hashlib.sha256(f"{label}\0{concept}".encode("utf-8")).digest()
    unit_interval_value = int.from_bytes(digest[:8], byteorder = "big")/(2**64 - 1)

    return (unit_interval_value - 0.5)*JITTER_WIDTH

def stimuli_type_colour(stimuli_type):
    return STIMULI_TYPE_COLOURS.get(stimuli_type, NEUTRAL_COLOUR)

def stimuli_type_legend_handles(stimuli_types):
    # colour swatches for plots whose model names, not marks, carry the stimulus-type colour
    return [
        Patch(
            color = stimuli_type_colour(stimuli_type), 
            label = f"{stimuli_type.capitalize()} stimuli (model name colour)"
        )
        for stimuli_type in sorted(set(stimuli_types))
    ]

def colour_tick_labels_by_stimuli_type(ax, stimuli_types, axes = "x",):
    """
    Colour each model name on the given axes ("x", "y" or "xy") by its stimulus type;
    the brain and anything else without a stimulus type stays black. Call after the tick
    labels are final, since set_xticks()/boxplot() rebuild them.
    """
    for axis_name in axes:
        axis = ax.xaxis if axis_name == "x" else ax.yaxis

        for tick_label, stimuli_type in zip(axis.get_ticklabels(), stimuli_types):
            tick_label.set_color(STIMULI_TYPE_COLOURS.get(stimuli_type, "black"))

def plot_model_points(ax, values, errors, stimuli_types,):
    # model-level values, with error bars unless errors is None: a neutral line joins the
    # models in axis order, and each point wears its stimulus type's colour and marker
    x = np.arange(len(values))
    values = np.asarray(values, dtype = float)
    errors = None if errors is None else np.asarray(errors, dtype = float)
    stimuli_types = np.asarray(stimuli_types)

    ax.plot(x, values, color = NEUTRAL_COLOUR, zorder = 1,)

    for stimuli_type in sorted(set(stimuli_types)):
        selected = stimuli_types == stimuli_type

        ax.errorbar(
            x[selected], 
            values[selected], 
            yerr = None if errors is None else errors[selected], 
            fmt = STIMULI_TYPE_MARKERS[stimuli_type], 
            color = stimuli_type_colour(stimuli_type), 
            zorder = 2, 
            label = f"{stimuli_type.capitalize()} stimuli", 
        )

# similarity-measure colour code of the plots that compare the measures: Okabe-Ito blue,
# reddish purple and sky blue, colour-blind safe and distinct from the stimulus-type colours,
# which these plots keep for the model names
SIMILARITY_TYPE_COLOURS = {
    "cosine": "#0072B2", 
    "pearson": "#CC79A7", 
    "spearman": "#56B4E9", 
}

def plot_similarity_type_points(ax, values, errors, stimuli_types, similarity_type,):
    # one similarity measure's model-level values: a thin line in the measure's colour joins
    # the models, the error bars are half transparent and each point keeps its stimulus
    # type's marker
    x = np.arange(len(values))
    values = np.asarray(values, dtype = float)
    stimuli_types = np.asarray(stimuli_types)
    colour = SIMILARITY_TYPE_COLOURS[similarity_type]

    ax.plot(x, values, color = colour, linewidth = 0.5, zorder = 1,)
    ax.errorbar(
        x, 
        values, 
        yerr = np.asarray(errors, dtype = float), 
        fmt = "none", 
        ecolor = colour, 
        alpha = 0.5, 
        zorder = 2, 
    )

    for stimuli_type in sorted(set(stimuli_types)):
        selected = stimuli_types == stimuli_type

        ax.plot(
            x[selected], 
            values[selected], 
            linestyle = "none", 
            marker = STIMULI_TYPE_MARKERS[stimuli_type], 
            color = colour, 
            zorder = 3, 
        )

def similarity_type_legend_handles(similarity_types, stimuli_types):
    # the measures by colour, the stimulus types by marker shape in neutral grey
    return [
        Line2D(
            [], 
            [], 
            color = SIMILARITY_TYPE_COLOURS[similarity_type], 
            linewidth = 1.5, 
            label = f"{similarity_type.capitalize()} similarity"
        )
        for similarity_type in similarity_types
    ] + [
        Line2D(
            [], 
            [], 
            linestyle = "none", 
            marker = STIMULI_TYPE_MARKERS[stimuli_type], 
            color = NEUTRAL_COLOUR, 
            label = f"{stimuli_type.capitalize()} stimuli"
        )
        for stimuli_type in sorted(set(stimuli_types))
    ]

# the reference expected under the null: a dashed line
NULL_COLOUR = "grey"
NULL_LINE_STYLE = {"linestyle": "--", "linewidth": LINE_WIDTH, "color": NULL_COLOUR}

HYPERGEOMETRIC_NULL_LABEL = "Null expectation (hypergeometric)"
ENRICHMENT_NULL_LABEL = "Null expectation (enrichment = 1)"
SPEARMAN_NULL_LABEL = "Null expectation (no rank correlation)"
NULL_MEAN_LABEL = "Relabelling null mean"

def add_null_line(ax, y, label):
    ax.axhline(y, label = label, **NULL_LINE_STYLE)

def plot_null_means(ax, null_means):
    # each model's relabelling null mean as a grey dash
    ax.plot(
        np.arange(len(null_means)), 
        null_means, 
        linestyle = "none", 
        marker = "_", 
        color = NULL_COLOUR, 
        markersize = 6, 
        zorder = 1, 
        label = NULL_MEAN_LABEL, 
    )

def plot_concept_distributions(ax, labels, concept_df, value_column):
    # one jittered point per concept and a boxplot per model, at the position of its label;
    # concept_df has label, concept and value_column columns
    position_by_label = {label: position for position, label in enumerate(labels)}
    concepts = concept_df["concept"].astype(str)
    colour_by_concept = concept_colours(concepts)
    x_values = [
        position_by_label[label] + deterministic_jitter(label, concept)
        for label, concept in zip(concept_df["label"], concepts)
    ]
    values_by_label = concept_df.groupby("label")[value_column]
    boxplot_values = [
        values_by_label.get_group(label).to_numpy(dtype = float)
        for label in labels
    ]

    ax.scatter(
        x_values, 
        concept_df[value_column], 
        s = CONCEPT_POINT_SIZE, 
        c = concepts.map(colour_by_concept).tolist(), 
        alpha = concept_point_alpha(len(colour_by_concept)), 
        edgecolors = "none", 
        zorder = 2, 
    )
    ax.boxplot(
        boxplot_values, 
        positions = range(len(labels)), 
        widths = BOX_WIDTH, 
        showfliers = False, 
        boxprops = BOXPLOT_LINE_STYLE, 
        whiskerprops = BOXPLOT_LINE_STYLE, 
        capprops = BOXPLOT_LINE_STYLE, 
        medianprops = BOXPLOT_LINE_STYLE, 
        zorder = 3, 
    )
    mark_degenerate_boxplot_statistics(ax, boxplot_values)

def set_alignment_score_y_axis(ax):
    # alignment scores live in [0, 1]
    ax.set_ylim(0, 1)
    ax.set_yticks(np.linspace(0, 1, 6))

# vertical model names, which do not overlap even with 38 models in the text width
MODEL_TICK_ROTATION = 90

# the figures with one x-axis label per model or task: the labels X_TICK_SPACING apart in
# every figure, the spacing that fits the 38 Caption Scene models in the text width, and the
# axes AXES_HEIGHT high. X_LIMIT_PADDING is the room left of the first label and right of the
# last, in label spacings; PANEL_GAP separates side-by-side panels. The figure is drawn with
# FIGURE_MARGIN around the axes and cropped to its content, FIGURE_PAD around it, when saved
X_TICK_SPACING = 3.6/MM_PER_INCH
AXES_HEIGHT = 31/MM_PER_INCH
X_LIMIT_PADDING = 0.5
PANEL_GAP = 6/MM_PER_INCH
FIGURE_MARGIN = 80/MM_PER_INCH
FIGURE_PAD = 1/MM_PER_INCH

def create_model_figure():
    # no layout engine: size_axes() gives the axes their size and save_figure() crops
    return plt.subplots()

def size_axes(fig, axes, number_of_ticks):
    # panels side by side, each number_of_ticks label spacings wide and AXES_HEIGHT high
    panel_width = (number_of_ticks - 1 + 2*X_LIMIT_PADDING)*X_TICK_SPACING
    width = 2*FIGURE_MARGIN + len(axes)*panel_width + (len(axes) - 1)*PANEL_GAP
    height = 2*FIGURE_MARGIN + AXES_HEIGHT
    fig.set_size_inches(width, height)

    for panel, ax in enumerate(axes):
        left = FIGURE_MARGIN + panel*(panel_width + PANEL_GAP)
        ax.set_position(
            [left/width, FIGURE_MARGIN/height, panel_width/width, AXES_HEIGHT/height]
        )
        ax.set_xlim(-X_LIMIT_PADDING, number_of_ticks - 1 + X_LIMIT_PADDING)

def style_model_axes(
    ax, 
    models, 
    stimuli_types, 
    title, 
    y_label, 
    p_values, 
    q_values, 
    legend_handles, 
):
    # everything model figures share; call after boxplot(), which resets the ticks
    positions = np.arange(len(models))

    size_axes(ax.figure, [ax], len(models))
    ax.set_xticks(positions)
    ax.set_xticklabels(models, rotation = MODEL_TICK_ROTATION)
    ax.grid(axis = "y", alpha = 0.25)
    colour_tick_labels_by_stimuli_type(ax, stimuli_types)
    add_model_family_annotations(ax, models)

    # no asterisks when the figure has no model-level significance (p_values is None)
    if p_values is not None:
        annotate_significance(ax, positions, p_values, q_values)
        legend_handles = legend_handles + significance_legend_handles()

    ax.set_xlabel(MODEL_AXIS_LABEL)
    ax.set_ylabel(y_label)
    ax.set_title(title, pad = TITLE_PAD)
    add_legend(ax, legend_handles)

def add_model_family_annotations(ax, models,):
    # family names alternate between two rows above the axes, so that the names of
    # neighbouring small families do not overlap
    start = 0
    row = 0

    while start < len(models):
        family = model_family(models[start])
        end = start + 1

        while (end < len(models) and model_family(models[end]) == family):
            end += 1

        if start > 0:
            ax.axvline(
                start - 0.5, 
                linewidth = 0.6, 
                linestyle = "--", 
                color = NEUTRAL_COLOUR, 
                alpha = 0.6
            )

        midpoint = (start + end - 1)/2

        ax.text(
            midpoint, 
            1.0, 
            family.replace("_", " "), 
            transform = ax.get_xaxis_transform() + ScaledTranslation(
                0, 
                (2 + row*1.25*FONT_SIZE)/72, 
                ax.figure.dpi_scale_trans, 
            ), 
            ha = "center", 
            va = "bottom", 
            fontweight = "bold"
        )

        start = end
        row = 1 - row

def save_figure(fig, output_path):
    # the PNG at its printed size, and next to it the same figure as vector PDF for print. A
    # figure sized by size_axes() has no layout engine: its legend is placed now that its axes
    # are final, and it is cropped to its content; the others keep their size
    options = {}

    if fig.get_layout_engine() is None:
        if fig.legends:
            place_legend(fig)

        options = {"bbox_inches": "tight", "pad_inches": FIGURE_PAD}

    fig.savefig(output_path, dpi = FIGURE_DPI, **options)
    fig.savefig(Path(output_path).with_suffix(".pdf"), **options)
    plt.close(fig)

def plot_pairwise_heatmap(
    ax, 
    matrix, 
    cell_text, 
    labels, 
    model_metadata, 
    colour_limits, 
    colourbar_label, 
):
    # a labels x labels heatmap with cell_text written in each finite cell; NaN cells stay blank
    image = ax.imshow(
        np.ma.masked_invalid(matrix), 
        vmin = colour_limits[0], 
        vmax = colour_limits[1], 
        cmap = SEQUENTIAL_COLOURMAP, 
    )

    for (i, j), value in np.ndenumerate(matrix):
        if np.isfinite(value):
            ax.text(
                j, 
                i, 
                cell_text[i][j], 
                ha = "center", 
                va = "center", 
                color = contrasting_text_color(image, value), 
            )

    # model names only: the stimulus type is shown by the label colour
    tick_names = [
        label if label == "brain" else model_metadata[label]["model"]
        for label in labels
    ]
    stimuli_types = [
        None if label == "brain" else model_metadata[label]["stimuli_type"]
        for label in labels
    ]
    positions = np.arange(len(labels))

    ax.set_xticks(positions)
    ax.set_yticks(positions)
    ax.set_xticklabels(tick_names, rotation = 90)
    ax.set_yticklabels(tick_names)
    colour_tick_labels_by_stimuli_type(ax, stimuli_types, axes = "xy")
    ax.set_xlabel(PAIRWISE_AXIS_LABEL)
    ax.set_ylabel(PAIRWISE_AXIS_LABEL)

    # fraction/pad size the bar to the square heatmap, so it no longer rises into the title
    colorbar = ax.figure.colorbar(image, ax = ax, fraction = 0.046, pad = 0.04)
    colorbar.set_label(colourbar_label)

    # the bottom-left corner, under the row names, is the only area free of labels
    ax.figure.legend(
        handles = stimuli_type_legend_handles(
            [stimuli_type for stimuli_type in stimuli_types if stimuli_type is not None]
        ), 
        loc = "lower left", 
        frameon = False, 
    )

def mark_degenerate_boxplot_statistics(ax, boxplot_values):
    """
    Draw a visible marker over any boxplot whose quartiles collapse onto each
    other (Q1 == Q3, or the median coincides with Q1 or Q3). Matplotlib renders
    such boxes as a flat, easy-to-miss line rather than raising a warning, so
    without this marker a real "no spread" result looks identical to missing
    data. Black with a white edge rather than red, which protanopes see as near-black.
    """
    labelled = False

    for position, values in enumerate(boxplot_values):
        if len(values) == 0:
            continue

        q1 = np.quantile(values, 0.25)
        median = np.median(values)
        q3 = np.quantile(values, 0.75)

        if not (np.isclose(q1, q3) or np.isclose(median, q1) or np.isclose(median, q3)):
            continue

        ax.plot(
            position, 
            median, 
            marker = "D", 
            color = "black", 
            markeredgecolor = "white", 
            markersize = MARKER_SIZE, 
            zorder = 4, 
            linestyle = "none", 
            label = (
                "Degenerate box (zero-width quartile range)" if not labelled else None
            ), 
        )
        labelled = True
