import numpy as np
import pytest
from src.physics_distillation import biomass, density_multiplier, hybrid_strip, srs_mean_variance, structure
from src.conformal_registry import deduction, group_intervals


def test_allometry():
    assert structure(10, 0.5, np.log(2), 2, 1) == pytest.approx(100)


def test_density_factor():
    np.testing.assert_allclose(biomass([10,20],[0.5,2]),[5,40])


@pytest.mark.parametrize("height,cover", [(0,0.8), (3,0), (4,1.1), (np.nan,0.5)])
def test_invalid_allometry(height, cover):
    with pytest.raises(ValueError):
        structure(height,cover,0,1,1)


def test_calibration_geometric():
    assert density_multiplier([1,4],[1,1])==pytest.approx(2)


def test_bounds_and_shrinkage():
    assert density_multiplier([100],[1])==3
    assert density_multiplier([0.1],[1])==0.35
    assert density_multiplier([4],[1],0.5)==pytest.approx(2)


def test_bessel_cochran():
    assert srs_mean_variance([1,3],10)==pytest.approx(0.8)


def test_census_variance():
    assert srs_mean_variance([2,4,6],3)==0


@pytest.mark.parametrize("values,N", [([2],2),([1,2,3],2),([0,np.nan],4)])
def test_srs_invalid(values,N):
    with pytest.raises(ValueError):
        srs_mean_variance(values,N)


def test_ranked_strip_ties():
    np.testing.assert_equal(hybrid_strip([1,2,3,4],[5,6,7,8],[5,1,5,0],0.25),[5,2,3,4])


def test_calibration_excludes_held_group():
    lo,hi=group_intervals([99,1,1,1],[1]*4,[0.2]*4,["a","b","b","b"],0.5)
    assert (lo[0],hi[0])==(1,1)


def test_unattainable_conformal_rank():
    lo,hi=group_intervals([1,2],[1,2],[1,1],[0,1],0.05)
    assert np.isinf(hi).all() and (lo==0).all()


def test_group_requirement():
    with pytest.raises(ValueError):
        group_intervals([2,3],[2,3],[1,1],["same","same"])


@pytest.mark.parametrize("h,expected",[(0,0),(0.10,0),(0.31,0.21),(1,0.90),(1.001,1)])
def test_arr_schedule(h,expected):
    assert deduction(h,"VM0047")==pytest.approx(expected)


def test_trees_ratio():
    assert deduction(0.45,"TREES")==pytest.approx(0.45*0.524417/1.645006)


def test_negative_uncertainty():
    with pytest.raises(ValueError):
        deduction(-0.1,"TREES")
