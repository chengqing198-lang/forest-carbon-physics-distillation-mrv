"""Check matched estimates and admission decisions against the released records."""
import json
import numpy as np
import pandas as pd
import pytest
from scripts.replay_matched import DATA, paired, refit


def load(name):
    return pd.read_csv(DATA / (name + ".csv"))


def test_information_boundary():
    d = load("country_information")
    assert len(d) == 637 and d.record_density.sum() == 452
    assert d.plotID.str.startswith("FOS_").sum() == 455
    assert (d.ae_year - d.census_year > 5).sum() == 409
    for col, expected in zip(["EO_ZeroShot", "Regional", "TraitPrior"], [134.879, 127.704, 118.551]):
        assert np.sqrt(np.mean((d[col] - d.AGB_true_Mgha)**2)) == pytest.approx(expected, abs=.00051)


def test_country_replay():
    arms, floors, values = paired()
    for key, expected in [
        ("EO_ZeroShot", [132.419, 115.925, 117.604, 91.979, 98.959]),
        ("Regional", [125.186, 112.405, 112.884, 94.010, 93.171]),
        ("TraitPrior", [116.366, 107.665, 106.402, 88.837, 89.668]),
    ]:
        actual = [arms[key][i] for i in ["zero", "k4", "fresh_k4", "independent_zero", "independent_k4"]]
        np.testing.assert_allclose(actual, expected, atol=.00051)
    np.testing.assert_allclose([floors[k] for k in ["EO_ZeroShot0", "EO_ZeroShot4", "TraitPrior0", "TraitPrior4"]],
                               [87.73, 55.34, 70.54, 51.64], atol=.005)
    np.testing.assert_allclose(values, [[1382.75, -24.34], [1262.10, -42.28], [3649.72, 2144.66]], atol=.005)


def test_trajectory():
    assert refit() == pytest.approx(117.719, abs=.00051)


def test_unit_rollup():
    u = load("subtaskA_unit_loso_424")
    r = load("subtaskA_region_regime_424")
    keys = ["region", "population", "model", "regime", "prior", "donor_mode", "cohort"]
    groups = u.groupby(keys, dropna=False)
    assert len(u) == 5911 and len(groups) == len(r) == 409
    for row in r.itertuples():
        h = groups.get_group(tuple(getattr(row, key) for key in keys))
        assert len(h) == row.n_units
        rmse = np.sqrt(np.average(h.rmse_Mgha**2, weights=h.eval_n_per_draw))
        assert rmse == pytest.approx(row.rmse_Mgha, abs=1e-8)
    v = u.query("population=='All' and model=='Deep_250k'")
    assert len(v[v.regime.str.startswith("R2_")]) == 57
    assert len(v[(v.cohort=="all_units") & v.regime.str.startswith("R0_")]) == 125
    h = v[v.regime.str.startswith(("R0_", "R2b_")) & (v.region=="Indo-Malaya") & (v.cohort=="matched_accessible4")]
    np.testing.assert_allclose(h.groupby("regime").mean_bias_Mgha.agg(lambda x:x.abs().mean()), [61.21,51.90],atol=.005)


def test_admission():
    g = load("subtaskA_indomalaya_gate_424")
    assert len(g)==82 and g.strict_R_nt_decision.eq("BLOCKED").all()
    assert g.R_nt_gate_max.min()>1 and sum(g.decision=="ADMITTED")==4
    t = g.query("population=='All' and model=='Deep_250k'")
    assert len(t)==24
    assert t.R_nt.min()==pytest.approx(5.84,abs=.005)
    assert t.R_nt.max()==pytest.approx(82.64,abs=.005)


def test_signed_and_stock_proxies():
    d = load("redd52_project_summary")
    x = d.refit_signed_tCO2e_scenario / 1e6
    assert len(x)==52 and (x>0).sum()==38 and (d.placebo_one_sided_p<.05).sum()==25
    assert round(x.sum(),2)==73.66 and round(x.clip(lower=0).sum(),2)==90.91
    assert round(x.clip(upper=0).sum(),2)==-17.26 and round(100*x.nlargest(5).sum()/x.clip(lower=0).sum(),2)==53.06
    v = load("redd52_regime_portfolio_summary").iloc[[9,21,27]]
    assert v.registry_proxy.eq("VM0047").all()
    a,b,c = v.modeled_retained_tCO2e.to_numpy()/1e6
    np.testing.assert_allclose([a,b,c,c-b,c-a],[14.48,33.06,59.38,26.33,44.91],atol=.005)


def test_coverage_and_cost():
    q = load("group_coverage").query("protocol=='lodo16'")
    assert q.hits.sum()==723 and round(q.pct.mean(),2)==86.28
    assert q.loc[q.group=="D04","hits"].item()==8
    d = load("campaign_contrasts")
    assert d.groupby("acquisition_case").dominates.sum().to_dict()=={"archive_available":4,"commissioned":36}
    assert (d[["M3_vm0047","ALS_vm0047","M3_trees2","ALS_trees2"]]>0).all().all()

