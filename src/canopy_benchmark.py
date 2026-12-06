"""Verify canopy transfer from published site statistics and separation receipts."""
import numpy as np
import pandas as pd

GATED = "Deep_Physics_CoverGated"
PHYSICS = "Deep_Physics_5Seed_Ensemble"
REGIONS = {
    "Europe": {"BavarianForest", "Hoydedata", "Sila", "LaGomera"},
    "Afrotropics": {"Gorongosa", "Odzala"},
    "IndoMalaya_Asia": {"CastlePeak", "Sepilok"},
    "NorthAmerica": {"PeaceAthabasca", "GaliuroWilderness", "RockyMountains"},
    "Neotropics": {"Chaco", "FodexPeru", "Gigante", "Nahuelbuta", "RioJari"},
    "Oceania_Australasia": {"Credo", "HawkesBayKaweka", "MountFincham", "NormanbyRiver"},
}


def spherical_firewall(receipt, sites):
    """Reconcile population counts and minimum post-exclusion arc distances."""
    if (not receipt["passed"] or receipt["radius_m"] != 6371008.8
            or receipt["threshold_m"] != 15000 or set(receipt["sites"]) != sites
            or "chord converted to arc" not in receipt["distance"]):
        raise ValueError("Invalid spherical distance specification")
    minimum = []
    counts = {}
    for name, population in receipt["populations"].items():
        distances = [r[name]["nearest_after_m"] for r in receipt["sites"].values()]
        actual = min(distances)
        if (not np.isfinite(distances).all() or actual < receipt["threshold_m"]
                or not np.isclose(actual, population["min_kept_dist_m"], rtol=0, atol=1e-6)
                or population["total"] - population["excluded"] != population["kept"]):
            raise ValueError(f"Invalid separation or retained count for {name}")
        counts[name] = population["kept"]
        minimum.append(actual)
    if min(minimum) != receipt["min_kept_dist_m"]:
        raise ValueError("Global and per-population separation disagree")
    return counts["unlabeled_lidar"], counts["neon"], min(minimum)


def site_medians(table, model, sites, scales):
    subset = table.loc[table.model.eq(model) & table.site.isin(sites)]
    by_site = subset.set_index(["scale", "site"]).sort_index()
    if (not by_site.index.is_unique or set(subset.scale) != set(scales)
            or len(by_site) != len(scales) * len(sites)
            or not np.isfinite(by_site[["R2", "rRMSE"]]).all().all()):
        raise ValueError(f"Incomplete site-by-scale metrics for {model}")
    return by_site.groupby(level="scale")[["R2", "rRMSE"]].median()


def check_across_sites(table, across, groups):
    """Replay both ordinary and pixel-weighted squared correlations."""
    at30 = table[table.scale == 30].set_index(["model", "site"])
    for row in across.itertuples():
        rows = at30.loc[row.model].loc[groups[row.group]]
        if row.scale != 30 or len(rows) != row.sites:
            raise ValueError("Inconsistent across-site support")
        x = rows[row.statistic + "_ALS"].to_numpy()
        y = rows[row.statistic + "_pred"].to_numpy()
        r2, weighted = np.nan, np.nan
        weights = rows.nb_pix.to_numpy()
        if len(rows) > 1:
            r2 = np.corrcoef(x, y)[0, 1] ** 2
            dx, dy = x - np.average(x, weights=weights), y - np.average(y, weights=weights)
            weighted = np.sum(weights * dx * dy)**2 / (sum(weights * dx**2) * sum(weights * dy**2))
        errors = (x - y)**2
        observed = [r2, weighted, np.sqrt(errors.mean()), np.sqrt(np.average(errors, weights=weights))]
        if not np.allclose(observed, [row.R2, row.wR2, row.RMSE, row.wRMSE],
                           rtol=0, atol=1e-5, equal_nan=True):
            raise ValueError(f"Across-site mismatch for {row.group}, {row.model}, {row.statistic}")


def voronoi_exclusion(summary):
    records = summary["voronoi_baseline_exclusions"]
    parity = summary["site_audits"]["BavarianForest"]["parity"]["voronoi"]
    if (records != [{"site": "BavarianForest", "baseline_issue": "duplicate_NormanbyRiver"}]
            or parity["status"] != "source_duplicate" or parity["duplicate_of"] != "NormanbyRiver"):
        raise ValueError("BavarianForest external Voronoi baseline exclusion is missing")
    return parity["measured_polygons"], parity["supplied_baseline_ids"]


def canopy_metrics(mean, p95, across, calibration, summary, firewall):
    sites = set.union(*REGIONS.values())
    europe = REGIONS["Europe"]
    if (set(summary["groups"]["all_landscapes"]) != sites or set(summary["sites"]) != sites
            or set(summary["groups"]["european_zero_shot"]) != europe or summary["smoke_mode"]):
        raise ValueError("Landscape inventory does not match the transfer cohort")
    scales = [10, 15, 20, 30, 40, 50, 60, 75, 100, 125, 150, 200, 250]
    out = {"gca_landscapes": len(sites), "gca_regions": len(REGIONS)}
    for model in [GATED, PHYSICS, "RidgeCV", "Lang", "Tolan", "Potapov"]:
        med = site_medians(mean, model, sites, scales)
        for scale in (10, 250):
            out[f"{model}_{scale}m_R2"] = float(med.at[scale, "R2"])
            out[f"{model}_{scale}m_rRMSE_pct"] = 100 * float(med.at[scale, "rRMSE"])
    p95_median = site_medians(p95, "Hp95_Ensemble", sites, [10, 20, 30, 50, 100, 250])
    for scale in (10, 250):
        out[f"p95_{scale}m_R2"] = float(p95_median.at[scale, "R2"])
        out[f"p95_{scale}m_rRMSE_pct"] = 100 * float(p95_median.at[scale, "rRMSE"])
    check_across_sites(mean, across, summary["groups"])
    transfer = site_medians(mean, GATED, europe, scales)
    out["europe_R2_30m"] = float(transfer.at[30, "R2"])
    out["europe_R2_250m"] = float(transfer.at[250, "R2"])
    physics30 = mean.loc[mean.scale.eq(30) & mean.model.eq(PHYSICS)].set_index("site")
    out["bavarian_forest_R2_30m"] = float(physics30.at["BavarianForest", "R2"])
    rio, = calibration.loc[calibration.site.eq("RioJari") & calibration.model.eq(PHYSICS)
                           & calibration.scale.eq(30) & calibration.k.eq(4)].itertuples()
    out.update(rio_full_rRMSE_pct=100 * float(physics30.at["RioJari", "rRMSE"]),
               rio_matched_before_pct=100 * rio.before_rRMSE_median,
               rio_four_patch_pct=100 * rio.after_rRMSE_median,
               rio_draws=rio.draws, rio_test_patches=rio.n_test)
    out["eligible_cells"], out["eligible_plots"], out["min_spherical_distance_m"] = spherical_firewall(firewall, sites)
    out["bavarian_measured_polygons"], out["duplicate_baseline_ids"] = voronoi_exclusion(summary)
    return out


def verify_voronoi_table(table, summary):
    """Rebuild the 95 archived patch summaries from the full derived CSV."""
    measured, duplicate_ids = voronoi_exclusion(summary)
    issue = table.baseline_issue.fillna("")
    flagged = table.loc[issue.ne("")]
    expected = {"Lang": 165, "Potapov": 165, "Tolan": 165}
    if (set(flagged.site) != {"BavarianForest"} or set(flagged.baseline_issue) != {"duplicate_NormanbyRiver"}
            or flagged.groupby("model").size().to_dict() != expected
            or flagged.patch_voronoi1km.nunique() != duplicate_ids):
        raise ValueError("Unexpected external Voronoi baseline rows")
    learned = table.loc[~table.model.isin(expected)]
    if learned.loc[learned.site.eq("BavarianForest"), "patch_voronoi1km"].nunique() != measured:
        raise ValueError("Measured BavarianForest patches are missing")
    values = ["R2", "RMSE", "MAE", "rRMSE", "bias"]
    index = ["model", "scale", "support"]
    polygon = table.loc[issue.eq("")].groupby(["site", *index])[values].mean().reset_index()
    centers = learned.groupby(["site", "model", "scale"])[["center_" + k for k in values]].mean()
    centers.columns = values
    both = pd.concat([polygon, centers.reset_index().assign(support="centers_10m")])
    replay = both.groupby(index)[values].mean().sort_index()
    archived = pd.DataFrame(summary["voronoi_1km"]).set_index(index).sort_index()
    if (not replay.index.equals(archived.index)
            or not np.allclose(replay, archived[values], atol=5e-6, rtol=0)):
        raise ValueError("Voronoi statistics disagree after duplicate exclusion")
    return {"rows": len(table), "external_rows_excluded": len(flagged), "summary_rows": len(replay)}
