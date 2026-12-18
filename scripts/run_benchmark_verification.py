"""Replay the headline benchmarks with packaged summaries and held-out measurements."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.canopy_benchmark import canopy_metrics, verify_voronoi_table
from src.spatial_aggregation import aggregation_metrics
from src.conformal_registry import deduction, group_intervals
from src.empirical_benchmarks import horizon_predictions, monitoring_portfolio
from src.pareto_frontier import bootstrap_costs, frontier_cost, nondominated
from src.physics_distillation import hybrid_strip, sparse_country_rmse
from src.sensitivity_audits import sensitivity_metrics

DATA = ROOT / "data"
REFERENCE_SHA256 = "d4ba5aa46d7dae6d0c77258db068368fa2c5e3e96870d35da85c137fb64a793f"


def text_digest(data):
    """Preserve numerical content across native Git line-ending conventions."""
    return hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()


def read(name):
    return pd.read_csv(DATA / (name + ".csv"), float_precision="round_trip")


def equal(label, actual, expected, tolerance):
    if not np.allclose(actual, expected, atol=tolerance, rtol=0):
        raise ValueError(f"{label}: observed {actual}, expected {expected}")


def strip_value(group):
    rng = np.random.default_rng(42)
    base, corrected, truth, score = group[["base","measured","truth","uncertainty"]].to_numpy().T
    for frac in (0.10, 0.15, 0.20, 0.25):
        random_errors = []
        for _ in range(200):
            picked = rng.choice(len(base), round(frac*len(base)), replace=False)
            hybrid = base.copy()
            hybrid[picked] = corrected[picked]
            random_errors.append(np.sqrt(np.mean((hybrid-truth)**2)))
    targeted = hybrid_strip(base, corrected, score, frac)
    gain = np.mean(random_errors) - np.sqrt(np.mean((targeted-truth)**2))
    return gain * 0.5 * 0.47 * 44/12 * 30


def replay():
    metrics = {}
    scaling = read("five_continent_scaling")
    tropical = read("tropical_predictions")
    metrics["cells"] = int(scaling.cells.max())
    metrics["tropical_zero"] = float(np.sqrt(np.mean((tropical.observed-tropical.predicted)**2)))
    metrics["tropical_four"] = sparse_country_rmse(tropical)[4]
    cv = read("holdout_predictions")
    coverage = read("conformal_coverage")
    for group, subset in cv.groupby("protocol"):
        metrics[group+"_ensemble"] = float(np.mean((subset.predicted_agb-subset.AGB_true_Mgha)**2)**0.5)
        for alpha in (0.1, 0.05):
            cluster = subset.domainID if group=="lodo16" else subset.siteID
            lo, hi = group_intervals(subset.AGB_true_Mgha, subset.predicted_agb, subset.log_scale, cluster, alpha)
            target = coverage[(coverage.grouping==group)&(coverage.nominal==f"nominal_{round(100*(1-alpha))}pct")].iloc[0]
            equal(group+" coverage",np.mean((subset.AGB_true_Mgha>=lo)&(subset.AGB_true_Mgha<=hi)),target.conformal,0.000051)
    loso = cv[cv.protocol=="loso31"]
    metrics["loso31_residual"] = float(np.mean((loso.residual_agb-loso.AGB_true_Mgha)**2)**0.5)
    equal("loso31 residual summary",metrics["loso31_residual"],float(scaling.query("population=='loso31' and learner=='residual network'").rmse.item()),1e-12)
    for cells, group in read("strip_predictions").groupby("cells"):
        metrics["strip_premium_"+str(cells)] = strip_value(group)

    designs = read("mrv_14tech_216designs_matrix")
    qc = designs.inventory_certainty_pct.to_numpy()
    cost = designs.monitoring_cost_usd_ha.to_numpy()
    frontier = nondominated(cost, qc)
    equal("frontier flags",frontier,designs.is_pareto_frontier,0)
    metrics.update(frontier=int(frontier.sum()),designs=int(len(cost)),technologies=int(designs.technology.nunique()))
    obs = read("cost_observations")
    simulated = bootstrap_costs(designs,obs)
    optimal = nondominated(simulated,qc)
    supplied = read("pareto_dominance_bootstrap").query("area_ha==1000 and mode=='family_acquisition' and comparator=='least_cost_at_least_equal_certainty'")
    for label, technology in [("field","Pure_Field_NFI_Plots"),("stereo","Aerial_Stereo_DAP_UAV_SfM"),("als","Uncalibrated_100pct_ALS")]:
        mask = designs.technology==technology
        if label=="field":
            mask &= designs.nominal_plots==4
        i, = np.flatnonzero(mask)
        metrics[label+"_cost_multiple"] = float(cost[i]/frontier_cost(cost,qc,qc[i]))
        metrics[label+"_dominated_pct"] = float(100*(~optimal[:,i]).mean())
        ratio = np.median(simulated[:,i]/simulated[:,qc>=qc[i]].min(axis=1))
        row = supplied[supplied.technology==technology].iloc[0]
        equal(label+" bootstrap",[ratio,metrics[label+"_dominated_pct"]],[row.cost_ratio_median,100*row.p_dominated],1e-8)

    biome = read("global_demography_biome_closure")
    zones = biome[biome.ecological_zone!="ALL"]
    metrics["intervals"] = int(zones.records.sum())
    metrics["closure_mae"] = float(np.average(zones.closure_mae,weights=zones.records))
    equal("biome closure",zones.mean_survivor_growth_MgAGB_ha_yr+zones.mean_recruitment_MgAGB_ha_yr-zones.mean_mortality_loss_MgAGB_ha_yr,zones.mean_net_MgAGB_ha_yr,1e-12)
    metrics["repeat_plots"] = len(read("temporal_418_repeat_plots"))
    metrics["trajectory_plots"] = len(read("plantation_8yr_trajectories"))
    h = read("laselva_horizon_metrics").query("model=='mean_and_gaps' and pair_scheme=='rolling' and outcome=='annual_Mg_ha_yr'")
    panel = read("laselva_plot_years")
    for row in h.itertuples():
        result = horizon_predictions(panel,row.horizon_years)
        for name in ("rmse","snr","sign_accuracy_pct"):
            equal(f"{row.horizon_years} years {name}",result[name],getattr(row,name),1e-8)
        metrics["rmse_year_"+str(row.horizon_years)] = result["rmse"]
    pole = read("laselva_repeat_precision").query("sample=='all_recorded_pairs'").iloc[0]
    metrics["pole_floor"] = float(pole.sigma_one_reading_m * np.sqrt(2/231) * pole.local_derivative_Mg_ha_per_m)
    equal("two-census floor",metrics["pole_floor"],pole.two_census_iid_delta_floor_Mg_ha,1e-10)

    projects = read("redd52_project_summary")
    portfolios = read("redd52_regime_portfolio_summary").query("portfolio=='all52_positive_part'")
    metrics["projects"] = int(projects.project_id.nunique())
    for regime,tech,plots,strip in [("ii","Satellite_embedding",0,0),("v","Physics_no_flight",4,0),("vi","Targeted_strip",4,25),("vii","Calibrated_100pct_ALS",20,100)]:
        selected = designs[(designs.technology==tech)&(designs.nominal_plots==plots)&(designs.strip_or_als_pct==strip)]
        selected = selected[selected.model == portfolios[portfolios.regime==regime].model.iloc[0]]
        if len(selected)!=1:
            raise ValueError(f"ambiguous monitoring design {regime}")
        row=selected.iloc[0]
        for reg,key in [("TREES","ART_TREES_2.0"),("VM0047","VM0047")]:
            retained = 1-deduction(row.relative_half_width90_pct/100,reg)
            calculated = monitoring_portfolio(projects,row.fixed_usd_ha,row.expected_effective_plots,row.plot_cost_usd,retained)
            p=portfolios[(portfolios.regime==regime)&(portfolios.registry_proxy==key)].iloc[0]
            equal("single campaign",calculated["cost"],p.one_campaign_usd,0.01)
            equal("positive conservation",calculated["positive"],p.modeled_positive_additional_tCO2e,0.1)
            equal("retained volume",calculated["retained"],p.modeled_retained_tCO2e,1)
            if regime=="v":
                metrics["retained_"+reg] = calculated["retained"]/1e6
                metrics["positive_Mt"] = calculated["positive"]/1e6
                metrics["campaign_MUSD"] = calculated["cost"]/1e6
                metrics["cost_share_pct"] = calculated["cost_share_pct"]
                metrics["avoided_ha"] = calculated["net_ha"]
    costs = read("transaction_mrv_costs_summary").query("dimension=='all' and unit=='2022_USD_per_tCO2e'")
    for label in ("TRC","MRV"):
        values=obs[label+"_perC"].dropna()
        s=costs[costs.boundary==label].iloc[0]
        equal(label+" costs",[len(values),values.median()],[s.observations,s["median"]],1e-10)
        metrics[label+"_median"] = float(values.median())
        metrics[label+"_records"] = len(values)
    def receipt(name):
        return json.loads((DATA / (name + ".json")).read_bytes())

    canopy = receipt("GCA20_BENCHMARK_SUMMARY")
    metrics.update(canopy_metrics(
        read("gca20_cross_scale_metrics"), read("gca20_cross_scale_p95_metrics"),
        read("gca20_across_site_summary"), read("gca20_sparse_calibration"), canopy,
        receipt("GCA20_FIREWALL_RECEIPT")))
    metrics.update(aggregation_metrics(
        read("multiscale_aggregation_curves"), read("multiscale_error_decomposition"),
        read("multiscale_mrv_pareto_grid"), read("multiscale_smallholder_pooling"),
        receipt("MULTISCALE_AGGREGATION_SUMMARY"), designs))
    metrics.update(sensitivity_metrics(
        read("trajectory_dedup_metrics"), read("neon_wd_covariance_counterfactual"),
        read("tropical_k4_new_site_audit"), read("frontier_gca20_metric_temporal_gates"),
        read("frontier_gca20_voronoi_geographic_cal"), read("frontier_biomass_strict_gates"),
        read("calibration_review_gca20_height"), read("calibration_review_bareground_10m"),
        read("calibration_review_biomass_conservation")))
    return metrics


def verify():
    reference = (DATA/"reference_benchmarks.json").read_bytes()
    if text_digest(reference)!=REFERENCE_SHA256:
        raise ValueError("reference benchmark file differs from the release")
    locked = json.loads(reference)
    for name, expected in locked["sha256"].items():
        if text_digest((DATA/name).read_bytes())!=expected:
            raise ValueError(f"input differs from the release: {name}")
    metrics = replay()
    for key,(value,tolerance) in locked["expected"].items():
        equal(key,metrics[key],value,tolerance)
    return {"result":"PASS","benchmarks":metrics,"verified_data_files":len(locked["sha256"])}


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--voronoi-csv", type=Path, help="Also replay the full external patch table")
    args = parser.parse_args()
    try:
        report = verify()
        if args.voronoi_csv:
            patch_table = pd.read_csv(args.voronoi_csv, low_memory=False, float_precision="round_trip")
            summary = json.loads((DATA / "GCA20_BENCHMARK_SUMMARY.json").read_bytes())
            report["voronoi_table"] = verify_voronoi_table(patch_table, summary)
        print(json.dumps(report, indent=2, allow_nan=False))
    except (ValueError,ArithmeticError,OSError,KeyError,IndexError) as error:
        print(json.dumps({"result":"FAIL","reason":str(error)}))
        raise SystemExit(1)
