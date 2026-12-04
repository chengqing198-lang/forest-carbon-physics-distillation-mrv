import numpy as np
import pandas as pd
import pytest
from scripts.run_benchmark_verification import read,verify
from src.empirical_benchmarks import change_metrics,demographic_flux,horizon_predictions,monitoring_portfolio,synthetic_control


def test_flux_closure():
    mae,ratio=demographic_flux([6,4],[0,1],[4,3],[2,2])
    assert mae==0 and ratio==4.5


def test_zero_net_excluded():
    assert demographic_flux([2,4],[0,0],[2,0],[0,4])==(0,1)


def test_corrupt_flux():
    assert demographic_flux([3],[1],[2],[3])[0]==1


def test_signed_annual_error():
    v=change_metrics([2,-2],[0,-2],2)
    assert v["rmse"]==pytest.approx(np.sqrt(2)/2)
    assert v["snr"]==pytest.approx(2)
    assert v["sign_accuracy_pct"]==50


def test_constant_donor_match():
    w,area=synthetic_control([1,0],[[1,0],[0,1]],[3],[[7,10]])
    np.testing.assert_allclose(w,[1,0],atol=1e-8)
    assert area==pytest.approx(4)


def test_positive_part_at_project_level():
    df=pd.DataFrame(dict(area_ha=[10,20],refit_synthetic_loss_ha=[3,1],observed_post_loss_ha=[1,2],mean_field_agb_Mg_ha=[100,100]))
    v=monitoring_portfolio(df,2,4,100,0.5)
    assert v["net_ha"]==1 and v["cost"]==860
    assert v["retained"]==pytest.approx(100*0.47*44/12)


def test_capped_floor():
    p=read("laselva_repeat_precision").iloc[0]
    assert p.n_pairs==2451 and p.both_above15_count==1858
    assert p.two_census_iid_delta_floor_Mg_ha==pytest.approx(0.559,abs=.0005)


def test_plot_holdout_horizon():
    v=horizon_predictions(read("laselva_plot_years"),8)
    assert v["rmse"]==pytest.approx(1.26,abs=.005)
    assert v["sign_accuracy_pct"]==pytest.approx(81.6,abs=.05)


def test_repeat_inventory():
    df=read("temporal_418_repeat_plots")
    assert len(df)==418 and df.siteID.nunique()==27
    assert df.d_ln_WD.abs().median()*100==pytest.approx(.34,abs=.005)


def test_portfolio_support():
    p=read("redd52_project_summary")
    assert len(p)==52 and p.units.sum()==65 and p.country.nunique()==12


def test_whole_release_replay():
    assert verify()["result"]=="PASS"
