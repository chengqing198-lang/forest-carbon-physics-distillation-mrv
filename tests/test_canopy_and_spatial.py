import json
import pandas as pd
import pytest

from scripts.run_benchmark_verification import DATA, read
from src.canopy_benchmark import REGIONS, canopy_metrics, spherical_firewall, voronoi_exclusion
from src.spatial_aggregation import aggregation_metrics, frontier_interval, matched_floor, pooled_budget


def receipt(name):
    return json.loads((DATA / (name + ".json")).read_bytes())


@pytest.fixture(scope="module")
def canopy():
    return canopy_metrics(read("gca20_cross_scale_metrics"), read("gca20_cross_scale_p95_metrics"),
                          read("gca20_across_site_summary"), read("gca20_sparse_calibration"),
                          receipt("GCA20_BENCHMARK_SUMMARY"), receipt("GCA20_FIREWALL_RECEIPT"))


def test_landscape_coverage_and_cross_scale_medians(canopy):
    assert (canopy["gca_landscapes"], canopy["gca_regions"]) == (20, 6)
    for scale, r2, error in [(10, .514, 63.1), (250, .796, 37.9)]:
        assert canopy[f"Deep_Physics_CoverGated_{scale}m_R2"] == pytest.approx(r2, abs=.0005)
        assert canopy[f"Deep_Physics_CoverGated_{scale}m_rRMSE_pct"] == pytest.approx(error, abs=.05)


def test_unseen_europe_and_disjoint_riojari_patches(canopy):
    assert canopy["bavarian_forest_R2_30m"] == pytest.approx(.900, abs=.0005)
    assert canopy["europe_R2_30m"] == pytest.approx(.799, abs=.0005)
    assert (canopy["rio_matched_before_pct"], canopy["rio_four_patch_pct"]) == pytest.approx((58.68, 25.93), abs=.005)
    assert (canopy["rio_draws"], canopy["rio_test_patches"]) == (200, 3857)


def test_spherical_retention_and_one_site_breach(canopy):
    assert (canopy["eligible_cells"], canopy["eligible_plots"]) == (234442, 756)
    assert canopy["min_spherical_distance_m"] == pytest.approx(15008.2, abs=.05)
    firewall = receipt("GCA20_FIREWALL_RECEIPT")
    firewall["sites"]["Sila"]["neon"]["nearest_after_m"] = 14999.9
    with pytest.raises(ValueError, match="separation"):
        spherical_firewall(firewall, set.union(*REGIONS.values()))


def test_voronoi_exclusion_is_specific_to_external_baselines():
    summary = receipt("GCA20_BENCHMARK_SUMMARY")
    assert voronoi_exclusion(summary) == (122, 33)
    summary["voronoi_baseline_exclusions"][0]["site"] = "NormanbyRiver"
    with pytest.raises(ValueError, match="exclusion"):
        voronoi_exclusion(summary)


@pytest.fixture(scope="module")
def spatial():
    return aggregation_metrics(read("multiscale_aggregation_curves"), read("multiscale_error_decomposition"),
                               read("multiscale_mrv_pareto_grid"), read("multiscale_smallholder_pooling"),
                               receipt("MULTISCALE_AGGREGATION_SUMMARY"), read("mrv_14tech_216designs_matrix"))


def test_spatial_support_and_independent_cell_gap(spatial):
    assert spatial["tropical_gap_100000ha"] == pytest.approx(1247.76, abs=.005)
    assert spatial["height_pairs"] == 187972999
    assert spatial["height_range_km"] == pytest.approx(.435, abs=.0005)


@pytest.mark.parametrize("protocol,before,after,pct,targets", [
    ("PanTropical", 87.73, 55.34, -36.9, 571), ("LODO16", 58.63, 49.45, -15.7, 680)])
def test_disjoint_target_floor(spatial, protocol, before, after, pct, targets):
    assert (spatial[protocol + "_floor_before"], spatial[protocol + "_floor_after"]) == pytest.approx((before, after), abs=.005)
    assert spatial[protocol + "_floor_change_pct"] == pytest.approx(pct, abs=.05)
    assert spatial[protocol + "_targets"] == targets


def test_mismatched_target_counts_are_rejected():
    table = read("multiscale_error_decomposition")
    table.loc[table.design.eq("Physics_k4"), "scored_plots_per_draw"] -= 1
    with pytest.raises(ValueError, match="supports"):
        matched_floor(table, "PanTropical", "country", "Physics_k4")


@pytest.mark.parametrize("registry", ["trees", "vm0047"])
def test_continuous_share_frontier(spatial, registry):
    for design, expected in [("Physics_4", (740.74, 24000)), ("Strip25_4", (592.59, 1055.72))]:
        prefix = f"{registry}_{design}_"
        assert (spatial[prefix + "from_ha"], spatial[prefix + "through_ha"]) == pytest.approx(expected, abs=.005)


@pytest.mark.parametrize("other_share,closed", [(90, True), (95, False)])
def test_equal_cost_at_a_crossing(other_share, closed):
    frame = pd.DataFrame({"fixed_usd_ha": [1, 2], "expected_effective_plots": [1, 0],
                          "creditable_share_trees_pct": [90, other_share]}, index=["target", "other"])
    assert frontier_interval(frame, "target", "trees", 100, [50, 500]) == (100, 500, closed, True)


def test_cooperative_budget_is_per_project_hectare(spatial):
    assert (spatial["standalone_50ha"], spatial["pooled_50ha"]) == pytest.approx((120.25, 12.25))
    pool = read("multiscale_smallholder_pooling")
    pool.loc[pool.projects.eq(10), "cooperative_usd_ha"] *= 10
    with pytest.raises(ValueError, match="budget"):
        pooled_budget(pool, .25)
