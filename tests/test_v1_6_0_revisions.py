
import json
from pathlib import Path

import pytest

DATA = Path(__file__).resolve().parents[1] / "data"


def load(name):
    return json.loads((DATA / name).read_bytes())


def test_eudr_pair_level_screen():
    data = load("case2_eudr_laselva_vm0047.json")
    assert data["cutoff"] == "2020-12-31"
    pairs = data["xishuangbanna"]
    for subset, n, gedi, physics, gedi_pct, physics_pct in (
        ("all", 1529, 999, 283, 65.34, 18.51),
        ("both_shots_by_cutoff", 984, 626, 181, 63.62, 18.39),
        ("later_shot", 545, 373, 102, 68.44, 18.72),
    ):
        row = pairs[subset]
        assert row["n"] == n
        for method, count, percentage in (
            ("gedi_agbd", gedi, gedi_pct), ("M4_Physics_SemiSup", physics, physics_pct)
        ):
            result = row[method]
            assert result["inversions"] == count
            assert result["inversion_pct"] == pytest.approx(100 * count / n)
            assert round(result["inversion_pct"], 2) == percentage
    assert pairs["all"]["reversed_to_correct_order"] == 811


def test_laselva_vm0047_dynamic_control_replay():
    data = load("case2_eudr_laselva_vm0047.json")["la_selva"]
    assert (data["plots"], data["censuses"], data["intervals"]) == (18, 22, 21)
    gaps = data["annual_abs_gap_tCO2e_ha"]
    assert [round(gaps[key], 2) for key in ("static", "natural")] == [2.78, 1.74]
    primary = data["scenarios"][data["main"]]
    assert (primary["intervals"], primary["natural_hits"], primary["mixed_hits"]) == (11, 0, 9)
    endpoints = [r for r in data["primary_young_rubber_25pct_endpoints"] if r["freeze_year"] == 2007]
    assert len(endpoints) == 11 and all(row["rubber_weight"] == 0.25 for row in endpoints)
    assert not any(row["natural_trigger"] for row in endpoints)
    triggered = [row["mixed_PB_t"] for row in endpoints if row["mixed_trigger"]]
    assert len(triggered) == 9
    assert data["triggered_pb_range"] == [min(triggered), max(triggered)]
    assert [round(x, 3) for x in data["triggered_pb_range"]] == [1.450, 2.315]
    assert data["vm0047_eligible"] is False


def test_neon_spatial_overlap_and_gain_attribution():
    data = load("v1_6_0_spatial_and_ablation_audit.json")
    assert data["neon_spatial_overlap"] == {
        "km": [50, 100, 150, 200, 250],
        "siteID": [11, 17, 18, 24, 24],
        "domainID": [2, 2, 2, 2, 2],
    }
    assert data["exp1b_rmse_Mg_ha"] == pytest.approx({
        "NDVI greenness": 147.50953566,
        "Multi-band fit": 128.91211811,
        "Embedding fit": 126.9617929,
        "Factorized (plots)": 124.78677409,
        "Distilled (24.8k)": 121.85975542,
        "Distilled (+5%)": 117.20185666,
        "True lidar + ρ*": 95.98294508,
    })
    shares = data["exp1d_effective_density_variance_share_pct"]
    assert shares["plot"] == pytest.approx([67.371092, 72.592390, 74.650567])
    assert shares["site"] == pytest.approx([65.016097, 85.498596, 87.460665])

