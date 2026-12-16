# written with AI assistance: Claude Code, Claude Opus 5.5 (claude-opus-5-5)
# last AI edit: 2026-12-15, see docs/changelog/developers/ for details
import argparse
import json

import numpy as np
import pandas as pd
from scipy.stats import pearsonr, rankdata

YEO7_NETWORKS = [
    "Vis",
    "SomMot",
    "DorsAttn",
    "SalVentAttn",
    "Limbic",
    "Cont",
    "Default",
]

def pearson(x, y):
    return pearsonr(x, y)[0]

def spearman(x, y):
    return pearson(rankdata(x), rankdata(y))

def ols(x, y):
    slope, intercept = np.polyfit(x, y, 1)

    return slope, intercept

def rmse(x, y):
    return float(np.sqrt(np.mean((np.asarray(x) - np.asarray(y))**2)))

def parcel_table(isc, tasks, shapes_tasks, labels):
    # per parcel: each Shapes task against the mean and SD of the 16 other tasks
    other = isc.loc[[task for task in tasks if task not in shapes_tasks]]
    physical, social = (isc.loc[task] for task in shapes_tasks)
    mean, sd = other.mean(), other.std(ddof = 1)
    ranks = isc.rank(ascending = False, method = "first")
    shapes_mean = 0.5*(physical + social)
    table = pd.DataFrame(
        {
            "parcel_idx": np.arange(1, isc.shape[1] + 1),
            "parcel_label": labels,
            "hemisphere": [label.split("_")[1] for label in labels],
            "network": [label.split("_")[2] for label in labels],
            "shapesphysical": physical.round(6).values,
            "shapessocial": social.round(6).values,
            "shapes_mean": shapes_mean.round(6).values,
            "diff_phys_minus_soc": (physical - social).round(6).values,
            "other16_mean": mean.round(6).values,
            "other16_sd": sd.round(6).values,
            "other16_median": other.median().round(6).values,
            "other16_min": other.min().round(6).values,
            "other16_max": other.max().round(6).values,
            "diff_physical": (physical - mean).round(6).values,
            "diff_social": (social - mean).round(6).values,
            "diff_shapes_mean": (shapes_mean - mean).round(6).values,
            "z_physical": ((physical - mean)/sd).round(4).values,
            "z_social": ((social - mean)/sd).round(4).values,
            "z_shapes_mean": ((shapes_mean - mean)/sd).round(4).values,
            "rank_physical_among_18": ranks.loc[shapes_tasks[0]].astype(int).values,
            "rank_social_among_18": ranks.loc[shapes_tasks[1]].astype(int).values,
        }
    )

    return table, mean.values

def story_table(isc, tasks, shapes_tasks):
    # each task against the leave-one-out mean of the 17 others and of the non-Shapes ones
    rows = []

    for task in tasks:
        vector = isc.loc[task].values
        others = isc.loc[[t for t in tasks if t != task]]
        non_shapes = isc.loc[[t for t in tasks if t != task and t not in shapes_tasks]]
        reference = non_shapes.mean().values
        difference = vector - reference
        z = difference/non_shapes.std(ddof = 1).values
        slope, intercept = ols(reference, vector)
        rows.append(
            {
                "story": task,
                "is_shapes": task in shapes_tasks,
                "mean_isc_200": round(float(vector.mean()), 6),
                "r_vs_loo_17": round(pearson(vector, others.mean().values), 4),
                "rho_vs_loo_17": round(spearman(vector, others.mean().values), 4),
                "r_vs_loo_nonshapes": round(pearson(vector, reference), 4),
                "rho_vs_loo_nonshapes": round(spearman(vector, reference), 4),
                "ols_slope_vs_nonshapes": round(slope, 4),
                "ols_intercept_vs_nonshapes": round(intercept, 4),
                "mean_diff_vs_nonshapes": round(float(difference.mean()), 6),
                "median_diff_vs_nonshapes": round(float(np.median(difference)), 6),
                "sd_diff_vs_nonshapes": round(float(difference.std(ddof = 1)), 6),
                "rmse_vs_nonshapes": round(rmse(vector, reference), 6),
                "n_parcels_diff_pos": int((difference > 0).sum()),
                "n_parcels_z_gt_2": int((z > 2).sum()),
                "n_parcels_z_lt_neg2": int((z < -2).sum()),
                "n_parcels_abs_z_gt_2": int((np.abs(z) > 2).sum()),
            }
        )

    return pd.DataFrame(rows).sort_values("r_vs_loo_nonshapes", kind = "stable")

def network_table(parcels):
    # per Yeo network, from the rounded parcel values as in the original script
    rows = []

    for network in YEO7_NETWORKS:
        group = parcels[parcels["network"] == network]
        rows.append(
            {
                "network": network,
                "n_parcels": len(group),
                "other16_mean_isc": round(group["other16_mean"].mean(), 5),
                "shapesphysical_mean_isc": round(group["shapesphysical"].mean(), 5),
                "shapessocial_mean_isc": round(group["shapessocial"].mean(), 5),
                "mean_diff_physical": round(group["diff_physical"].mean(), 5),
                "mean_diff_social": round(group["diff_social"].mean(), 5),
                "mean_z_physical": round(group["z_physical"].mean(), 3),
                "mean_z_social": round(group["z_social"].mean(), 3),
                "n_abs_z_gt_2_physical": int((group["z_physical"].abs() > 2).sum()),
                "n_abs_z_gt_2_social": int((group["z_social"].abs() > 2).sum()),
            }
        )

    return pd.DataFrame(rows)

def profile_statistics(vector, reference, differences, z):
    squares = np.sort(differences**2)[::-1]
    slope, intercept = ols(reference, vector)

    return {
        "pearson_r_vs_other16": round(pearson(vector, reference), 4),
        "spearman_rho_vs_other16": round(spearman(vector, reference), 4),
        "ols_slope": round(slope, 4),
        "ols_intercept": round(intercept, 4),
        "mean_diff": round(float(differences.mean()), 6),
        "median_diff": round(float(np.median(differences)), 6),
        "iqr_diff": round(
            float(np.quantile(differences, 0.75) - np.quantile(differences, 0.25)),
            6,
        ),
        "sd_diff": round(float(differences.std(ddof = 1)), 6),
        "min_diff": round(float(differences.min()), 6),
        "max_diff": round(float(differences.max()), 6),
        "rmse": round(rmse(vector, reference), 6),
        "n_parcels_positive_diff": int((differences > 0).sum()),
        "n_parcels_negative_diff": int((differences < 0).sum()),
        "n_parcels_z_gt_2": int((z > 2).sum()),
        "n_parcels_z_lt_neg2": int((z < -2).sum()),
        "n_parcels_abs_z_gt_2": int((np.abs(z) > 2).sum()),
        "top20_parcels_share_of_sq_diff": round(
            float(squares[:20].sum()/squares.sum()),
            4,
        ),
    }

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--tasks",
                        nargs = "+",
                        required = True)
    parser.add_argument("--isc_files",
                        nargs = "+",
                        required = True,
                        help = "the mean ISC profile of each task, in the order of --tasks")
    parser.add_argument("--atlas_labels",
                        required = True)
    parser.add_argument("--shapes_tasks",
                        nargs = "+",
                        required = True)
    parser.add_argument("--parcel_profile",
                        required = True)
    parser.add_argument("--story_profiles",
                        required = True)
    parser.add_argument("--network_summary",
                        required = True)
    parser.add_argument("--summary",
                        required = True)
    args = parser.parse_args()

    # load the mean ISC profile of every task and the Schaefer parcel labels
    tasks = args.tasks
    isc = pd.DataFrame(
        [np.load(path).astype(float) for path in args.isc_files],
        index = tasks,
    )

    with open(args.atlas_labels) as f:
        labels = [line.split("\t")[1] for line in f.read().splitlines()]

    # compute the parcel, task and network tables and the summary
    parcels, reference = parcel_table(isc, tasks, args.shapes_tasks, labels)
    stories = story_table(isc, tasks, args.shapes_tasks)
    networks = network_table(parcels)
    physical, social = (isc.loc[task].values for task in args.shapes_tasks)
    by_reference = parcels.sort_values(
        "other16_mean",
        ascending = False,
        kind = "stable",
    )
    top, rest = by_reference.iloc[:17], by_reference.iloc[17:]
    non_shapes = stories[~stories["is_shapes"]]
    summary = {
        "n_stories_total": len(tasks),
        "n_parcels": isc.shape[1],
        "shapesphysical_vs_shapessocial": {
            "pearson_r": round(pearson(physical, social), 4),
            "spearman_rho": round(spearman(physical, social), 4),
            "mean_diff_phys_minus_soc": round(float((physical - social).mean()), 6),
            "rmse": round(rmse(physical, social), 6),
        },
    }

    for name, vector, column in [
        ("shapesphysical", physical, "physical"),
        ("shapessocial", social, "social"),
        ("shapes_mean", 0.5*(physical + social), "shapes_mean"),
    ]:
        summary[f"{name}_vs_other16"] = profile_statistics(
            vector,
            reference,
            parcels[f"diff_{column}"].values,
            parcels[f"z_{column}"].values,
        )

    summary["nonshapes_16_loo_baseline"] = {
        f"{key}_{statistic}": round(
            float(getattr(np, statistic)(non_shapes[column])),
            4,
        )
        for key, column in [
            ("pearson_r", "r_vs_loo_nonshapes"),
            ("spearman_rho", "rho_vs_loo_nonshapes"),
        ]
        for statistic in ["min", "median", "max"]
    }
    summary["high_isc_top17_vs_remaining183"] = {
        f"{group}_mean_{quantity}_{column}": round(
            frame[f"{quantity}_{column}"].mean(),
            6 if quantity == "diff" else 3,
        )
        for quantity in ["diff", "z"]
        for column in ["physical", "social"]
        for group, frame in [("top17", top), ("rest183", rest)]
    }
    summary["hemisphere_summary"] = {
        f"{hemisphere}_mean_diff_{column}": round(
            parcels.loc[parcels["hemisphere"] == hemisphere, f"diff_{column}"].mean(),
            6,
        )
        for column in ["physical", "social"]
        for hemisphere in ["LH", "RH"]
    }

    # save the tables and the summary
    parcels.to_csv(args.parcel_profile, sep = "\t", index = False)
    stories.to_csv(args.story_profiles, sep = "\t", index = False)
    networks.to_csv(args.network_summary, sep = "\t", index = False)

    with open(args.summary, "w") as f:
        json.dump(summary, f, indent = 2)

if __name__ == "__main__":
    main()
