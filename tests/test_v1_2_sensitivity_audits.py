import pytest
from scripts import run_benchmark_verification as verifier


def test_v12_remediation_and_calibration_benchmarks():
    m = verifier.replay()
    assert m["v12_dedup_traj_all_rmse"] == pytest.approx(117.719, abs=0.001)
    assert m["v12_dedup_traj_young_rmse"] == pytest.approx(110.252, abs=0.001)
    assert m["v12_neon_wd_between_share_pct"] == pytest.approx(98.431, abs=0.01)
    assert m["v12_trop_k4_new_site_rmse"] == pytest.approx(106.402, abs=0.001)
    assert m["v12_frontier14_deep_cor2"] == pytest.approx(0.6353, abs=0.001)
    assert m["v12_voronoi_3km_covergated_rmse"] == pytest.approx(1.0006, abs=0.001)
    assert m["v12_neon_joint650_deep_rmse"] == pytest.approx(119.591, abs=0.002)
    assert m["v12_trop_joint59_deep_rmse"] == pytest.approx(118.416, abs=0.002)
    assert m["calibration_gca3km_m1_typical"] == pytest.approx(1.337, abs=0.002)
    assert m["calibration_gca3km_affine_typical"] == pytest.approx(0.640, abs=0.002)
    assert m["calibration_gca3km_affine_max"] > m["calibration_gca3km_m1_typical"]
    assert m["calibration_gca3km_power_typical"] == pytest.approx(1.007, abs=0.002)
    assert m["calibration_credo_power_bare_gt2_pct"] == pytest.approx(16.618, abs=0.01)
    assert m["calibration_trop_4site_affine_poszero_pct"] == pytest.approx(51.950, abs=0.01)
    assert m["calibration_neon_uncal_rmse"] < m["calibration_neon_affine_rmse"]
