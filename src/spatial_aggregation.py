"""Replay spatial error floors, variogram support and monitoring costs."""
import numpy as np

PORTFOLIOS = {
    "Physics_4": "Ours_250k_Physics_ZeroFlight/Deep_Physics_5Seed_Ensemble/0/4",
    "Strip25_4": "Ours_Targeted_Strip_Hybrid/Sf_ranked_structure/25/4",
}


def frontier_interval(designs, design_id, registry, plot_cost, domain):
    """Intersect the cost inequalities against every design of equal or higher share.

    Cost per hectare is a rate plus a campaign budget divided by area. At a
    crossing, a strictly higher retained share dominates even at equal cost.
    """
    target = designs.loc[design_id]
    score = f"creditable_share_{registry}_pct"
    low, high = map(float, domain)
    left_closed = right_closed = True
    efforts = designs.expected_effective_plots.fillna(0)
    campaign = plot_cost * (efforts - efforts.loc[design_id])
    rates = designs.fixed_usd_ha - target.fixed_usd_ha
    for rival in designs.index[designs[score] >= target[score]]:
        slope, intercept = rates.at[rival], campaign.at[rival]
        ties_allowed = bool(designs.at[rival, score] == target[score])
        if slope == 0:
            if intercept < 0 or (intercept == 0 and not ties_allowed):
                return None
            continue
        root = -intercept / slope
        if slope > 0 and root >= low:
            left_closed = ties_allowed and (root != low or left_closed)
            low = root
        elif slope < 0 and root <= high:
            right_closed = ties_allowed and (root != high or right_closed)
            high = root
    if low > high or (low == high and not (left_closed and right_closed)):
        return None
    return float(low), float(high), left_closed, right_closed


def verify_grid(grid, designs, economics):
    index = designs.set_index("design_id")
    if not index.index.is_unique:
        raise ValueError("Duplicate design in the monitoring matrix")
    scenarios = grid.groupby(["area_ha", "plot_cost_usd"])
    if (len(grid) != economics["pareto_rows"] or len(scenarios) != len(economics["scenarios"])
            or (grid.area_ha.min(), grid.area_ha.max()) != (50, 500000)):
        raise ValueError("Incomplete monitoring cost grid")
    for scenario in economics["scenarios"]:
        area, unit = scenario["area_ha"], scenario["plot_cost_usd"]
        rows = scenarios.get_group((area, unit)).set_index("design_id")
        if not rows.index.is_unique or set(rows.index) != set(index.index) or len(rows) != scenario["designs"]:
            raise ValueError("Incomplete survey design inventory")
        rates = index.loc[rows.index, "fixed_usd_ha"]
        effort = index.loc[rows.index, "expected_effective_plots"].fillna(0)
        if not np.allclose(rates + unit * effort / area, rows.cost_usd_ha, rtol=0, atol=1e-8):
            raise ValueError("Grid costs differ from acquisition plus plot cost")
    results = {}
    for registry in ("trees", "vm0047"):
        for name, design_id in PORTFOLIOS.items():
            record, = (r for r in economics["named_cost_share_pareto_membership"]
                       if r["registry"] == registry and r["plot_cost_usd"] == 1500 and r["design"] == name)
            bounds = record["tested_area_ha"]
            if bounds != [50, 500000]:
                raise ValueError("Incorrect area range for continuous frontier")
            actual = frontier_interval(index, design_id, registry, 1500, bounds)
            archived, = record["cost_share_frontier_intervals"]
            if (actual is None or not np.allclose(actual[:2], [archived["from_ha"], archived["through_ha"]],
                                                  atol=1e-7, rtol=0)
                    or actual[2:] != (archived["include_left"], archived["include_right"])
                    or actual[2:] != (False, False)):
                raise ValueError(f"Incorrect continuous frontier for {registry}, {name}")
            cells = grid.loc[grid.design_id.eq(design_id) & grid.plot_cost_usd.eq(1500)]
            on_frontier = (cells.area_ha > actual[0]) & (cells.area_ha < actual[1])
            if not np.array_equal(on_frontier, cells[f"pareto_cost_{registry}_share"]):
                raise ValueError("Sampled frontier differs from continuous interval")
            results[f"{registry}_{name}_from_ha"], results[f"{registry}_{name}_through_ha"] = actual[:2]
    return results


def matched_floor(decomposition, protocol, grouping, candidate):
    cohort = decomposition.loc[decomposition.protocol.eq(protocol) & decomposition.space.eq("Mg_ha")
                               & decomposition.support.eq("four_plot_disjoint")
                               & decomposition.grouping.eq(grouping)].set_index("design")
    if not cohort.index.is_unique:
        raise ValueError("Duplicate calibration design within target support")
    pair = cohort.loc[["Physics_k0", candidate]]
    if pair.scored_plots_per_draw.nunique() != 1 or pair.groups.nunique() != 1:
        raise ValueError("Calibration and reference target supports differ")
    before, after = np.sqrt(pair.group_bias_squared)
    return float(before), float(after), float(100 * (after / before - 1)), int(pair.scored_plots_per_draw.iloc[0])


def pooled_budget(pool, acquisition):
    """Replay all nominal four-plot budgets, including the ten-project scenario."""
    field = 4 * pool.plot_cost_usd / pool.area_per_project_ha
    standalone = acquisition + field
    shared = acquisition + field / pool.projects
    if not (np.allclose(standalone, pool.standalone_usd_ha) and np.allclose(shared, pool.cooperative_usd_ha)
            and np.allclose(standalone - shared, pool.saving_usd_ha)):
        raise ValueError("Pooling table disagrees with the four-plot campaign budget")
    mask = pool.area_per_project_ha.eq(50) & pool.plot_cost_usd.eq(1500) & pool.projects.eq(10)
    return float(standalone[mask].item()), float(shared[mask].item())


def aggregation_metrics(curves, decomposition, grid, pool, summary, designs):
    # The original monitoring matrix uses shorter names for three families.
    names = {"Satellite_embedding": "BlackBox_Foundation_AE64", "Physics_no_flight": "Ours_250k_Physics_ZeroFlight",
             "Targeted_strip": "Ours_Targeted_Strip_Hybrid", "M2_Embedding_BlackBox": "M2_AE64_BlackBox",
             "M3_Embedding_S2S1_BlackBox": "M3_AE64_S2S1_BlackBox"}
    ids = designs.design_id.map(lambda name: "/".join(names.get(part, part) for part in name.split("/")))
    designs = designs.assign(design_id=ids)
    row, = curves.loc[curves.protocol.eq("PanTropical") & curves.design.eq("Physics_k0")
                      & curves.support.eq("full") & curves.space.eq("Mg_ha")
                      & curves.area_ha.eq(100000)].itertuples()
    rmse = np.sqrt(row.spatial_random_variance + row.systematic_bias_squared)
    gap = rmse / row.naive_iid_se
    if not np.allclose([rmse, gap], [row.model_based_landscape_rmse, row.false_precision_ratio]):
        raise ValueError("Covariance-aware RMSE or independent-cell ratio differs")
    out = {"tropical_gap_100000ha": float(gap)}
    for protocol, group, candidate in [("PanTropical", "country", "Physics_k4"),
                                        ("LODO16", "siteID", "Physics_k4_audited_shrinkage")]:
        floor = matched_floor(decomposition, protocol, group, candidate)
        record, = (r for r in summary["matched_calibration_floor_changes"]
                   if r["protocol"] == protocol and r["space"] == "Mg_ha"
                   and r["baseline"] == "Physics_k0" and r["candidate"] == candidate)
        if not np.allclose(floor, [record["reference_floor_rms"], record["candidate_floor_rms"],
                                   -record["rms_floor_reduction_pct"], record["scored_plots_per_draw"]]):
            raise ValueError("Matched floor differs from the archived comparison")
        for key, value in zip(("floor_before", "floor_after", "floor_change_pct", "targets"), floor):
            out[f"{protocol}_{key}"] = value
    heights = [r for r in summary["semivariograms"] if r["protocol"] == "LiDAR"
               and r["design"] == "H_ALS_mean" and r["space"] == "height_m"]
    pooled, = (r for r in heights if r["support"] == "All_realms")
    best = min(pooled["candidates"], key=lambda r: r["weighted_normalized_squared_loss"])
    pairs = sum(r["pairs_in_interval"] for r in heights if r["support"] != "All_realms")
    if pairs != pooled["pairs_in_interval"] or best != pooled["selected"] or best["model"] != "spherical":
        raise ValueError("Height variogram support or fit disagrees with the pooled receipt")
    out.update(height_pairs=pairs, height_range_km=best["range_parameter_km"])
    out.update(verify_grid(grid, designs, summary["economics"]))
    fixed = designs.set_index("design_id").at[PORTFOLIOS["Physics_4"], "fixed_usd_ha"]
    out["standalone_50ha"], out["pooled_50ha"] = pooled_budget(pool, fixed)
    return out
