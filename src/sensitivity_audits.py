"""Verify v1.2.1 remediation, dual-strict frontier, and calibration functional-form audits."""
import pandas as pd


def _one(df: pd.DataFrame, **conds) -> pd.Series:
    sub = df
    for k, v in conds.items():
        sub = sub[sub[k] == v]
    if len(sub) != 1:
        raise ValueError(f"Expected 1 row for {conds}, found {len(sub)}")
    return sub.iloc[0]


def sensitivity_metrics(
    traj_dedup: pd.DataFrame,
    neon_wd: pd.DataFrame,
    trop_k4: pd.DataFrame,
    frontier_a_metric: pd.DataFrame,
    frontier_a_voronoi: pd.DataFrame,
    frontier_b_bio: pd.DataFrame,
    cal_height: pd.DataFrame,
    cal_bare: pd.DataFrame,
    cal_bio: pd.DataFrame,
) -> dict[str, float]:
    out: dict[str, float] = {}

    # 1. Deduplicated single-China trajectories (N=708; young N=17)
    r_all = _one(traj_dedup, design="one_China_unique_708", cohort="all", estimator="trajectory")
    r_young = _one(traj_dedup, design="one_China_unique_708", cohort="young", estimator="trajectory")
    out["v12_dedup_traj_all_rmse"] = float(r_all["rmse"])
    out["v12_dedup_traj_young_rmse"] = float(r_young["rmse"])
    out["v12_dedup_traj_young_r2"] = float(r_young["r2"])

    # 2. NEON wood-density between-site covariance (all 804 NEON plots) & strict unseen-site tropical k=4
    r_cov = _one(neon_wd, sample="NEON-31", model="Naive_Raw64D", metric="between_share_pct")
    out["v12_neon_wd_between_share_pct"] = float(r_cov["value"])
    r_k4_deep = _one(trop_k4, model="250k five-seed", region="all natural")
    out["v12_trop_k4_new_site_rmse"] = float(r_k4_deep["new_site_rmse_Mgha"])

    # 3. Dual-strict frontier: 14 contemporaneous high-pulse sites (30 m) & 789 common Voronoi 3 km split
    fm = frontier_a_metric.copy()
    fm["group"] = fm["group"].astype(str)
    r_14_deep = _one(
        fm,
        section="site_median",
        tier="Strict_2019_2021_14sites",
        group="30",
        model="Deep_Physics_5Seed_Ensemble",
        metric="cor2",
    )
    r_14_tolan_r2 = _one(
        fm,
        section="site_median",
        tier="Strict_2019_2021_14sites",
        group="30",
        model="Tolan",
        metric="R2_pred",
    )
    out["v12_frontier14_deep_cor2"] = float(r_14_deep["value"])
    out["v12_frontier14_tolan_pred_r2"] = float(r_14_tolan_r2["value"])

    vor_3km_cg = frontier_a_voronoi[
        (frontier_a_voronoi["section"] == "calibration_k4")
        & (frontier_a_voronoi["tier"] == "lower_to_upper_3km")
        & (frontier_a_voronoi["model"] == "Deep_Physics_CoverGated")
        & (frontier_a_voronoi["metric"] == "median_after_RMSE")
    ]["value"].dropna()
    if len(vor_3km_cg) != 12:
        raise ValueError(f"Expected 12 eligible sites for 3km lo->hi CoverGated, found {len(vor_3km_cg)}")
    out["v12_voronoi_3km_covergated_rmse"] = float(vor_3km_cg.median())

    # 4. Joint measurement-gated biomass (NEON n=650; pan-tropical n=59)
    r_neon650 = _one(
        frontier_b_bio,
        section="B1",
        tier="joint",
        group="all",
        model="P4_250k_Deep_Physics_5Seed_Ensemble",
        metric="RMSE_Mgha",
    )
    r_trop59 = _one(
        frontier_b_bio,
        section="B2",
        tier="joint",
        group="all",
        model="Scale_250k_5Realm_Deep_Physics_5Seed_Ensemble_TraitPrior",
        metric="RMSE_Mgha",
    )
    out["v12_neon_joint650_deep_rmse"] = float(r_neon650["value"])
    out["v12_trop_joint59_deep_rmse"] = float(r_trop59["value"])

    # 5. Calibration functional-form review (GCA20 3 km lo->hi, Credo 10 m bare ground, Tropical strict 4-site & NEON k=4)
    r_h_m1 = _one(
        cal_height,
        level="site_median",
        site="ALL",
        split="3km_lo2hi",
        model="Deep_Physics_5Seed_Ensemble",
        estimator="M1_Orig_Mult",
        variant="default",
        stratum="all",
    )
    r_h_aff = _one(
        cal_height,
        level="site_median",
        site="ALL",
        split="3km_lo2hi",
        model="Deep_Physics_5Seed_Ensemble",
        estimator="M3_RidgeAffine_Raw",
        variant="LOLO",
        stratum="all",
    )
    r_h_pow = _one(
        cal_height,
        level="site_median",
        site="ALL",
        split="3km_lo2hi",
        model="Deep_Physics_5Seed_Ensemble",
        estimator="M4_PowerLaw_LogShrink",
        variant="LOLO",
        stratum="all",
    )
    out["calibration_gca3km_m1_typical"] = float(r_h_m1["median_RMSE"])
    out["calibration_gca3km_affine_typical"] = float(r_h_aff["median_RMSE"])
    out["calibration_gca3km_affine_max"] = float(r_h_aff["absolute_max_RMSE"])
    out["calibration_gca3km_power_typical"] = float(r_h_pow["median_RMSE"])

    r_bare_pow = _one(
        cal_bare,
        site="Credo",
        split="W_to_E",
        model="physics_distilled",
        estimator="M4_PowerLaw_LogShrink",
        variant="fixed",
    )
    out["calibration_credo_power_bare_gt2_pct"] = float(r_bare_pow["bare_above2_pct"])

    r_bio_aff = _one(
        cal_bio,
        dataset="Tropical",
        region="All Natural",
        split="four_sites_unseen",
        model="Scale_250k_5Realm_Deep_Physics_5Seed_Ensemble_TraitPrior",
        level="pooled_draw",
        estimator="M3_RidgeAffine_Raw",
        variant="variance_scaled",
    )
    bio_aff_groups = cal_bio[
        (cal_bio["dataset"] == "Tropical")
        & (cal_bio["region"] == "All Natural")
        & (cal_bio["split"] == "four_sites_unseen")
        & (cal_bio["model"] == "Scale_250k_5Realm_Deep_Physics_5Seed_Ensemble_TraitPrior")
        & (cal_bio["level"] == "calibration_group")
        & (cal_bio["estimator"] == "M3_RidgeAffine_Raw")
        & (cal_bio["variant"] == "variance_scaled")
    ]
    if len(bio_aff_groups) != 10:
        raise ValueError(f"Expected 10 eligible countries for strict 4-site affine, found {len(bio_aff_groups)}")
    r_neon_m0 = _one(
        cal_bio,
        dataset="NEON",
        region="All NEON",
        split="within_LOSO_site",
        model="P4_250k_Deep_Physics_5Seed_Ensemble",
        level="pooled_draw",
        estimator="M0_Uncalibrated",
        variant="default",
    )
    r_neon_aff = _one(
        cal_bio,
        dataset="NEON",
        region="All NEON",
        split="within_LOSO_site",
        model="P4_250k_Deep_Physics_5Seed_Ensemble",
        level="pooled_draw",
        estimator="M3_RidgeAffine_Raw",
        variant="variance_scaled",
    )
    out["calibration_trop_4site_affine_rmse"] = float(r_bio_aff["mean_RMSE"])
    out["calibration_trop_4site_affine_poszero_pct"] = float(bio_aff_groups["positive_at_zero_draw_pct"].mean())
    out["calibration_neon_uncal_rmse"] = float(r_neon_m0["mean_RMSE"])
    out["calibration_neon_affine_rmse"] = float(r_neon_aff["mean_RMSE"])
    return out
