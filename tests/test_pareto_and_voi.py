import numpy as np
import pandas as pd
import pytest
from src.pareto_frontier import bootstrap_costs,frontier_cost,nondominated
from src.physics_distillation import hybrid_strip


def test_dominance_ties():
    np.testing.assert_equal(nondominated([1,1,1,3],[1,2,2,2]),[False,True,True,False])


def test_pareto_crossing():
    np.testing.assert_equal(nondominated([4,3,1],[8,6,2]),[True]*3)


def test_batched_frontier():
    np.testing.assert_equal(nondominated([[1,2],[4,2]],[2,3]),[[True,True],[False,True]])


def test_cost_interpolation():
    assert frontier_cost([2,10,12],[5,9,7],7)==6


def test_cost_at_duplicate_knot():
    assert frontier_cost([2,2,6],[4,4,8],4)==2


@pytest.mark.parametrize("cost,q",[([np.nan],[1]),([-1],[4]),([1,2],[1]),([],[])])
def test_invalid_design(cost,q):
    with pytest.raises(ValueError):
        nondominated(cost,q)


def test_constant_study_prices():
    frame=pd.DataFrame(dict(id=[1,1,2],MRV_perha=[2,2,2],monitoring_system=["field_assesment"]*3))
    designs=pd.DataFrame(dict(acquisition_order=[0,1],fixed_usd_ha=[1,10],plot_cost_usd=[1000]*2,expected_effective_plots=[4,0]))
    np.testing.assert_allclose(bootstrap_costs(designs,frame,draws=5),np.tile([5,10],(5,1)))


def test_empty_strip_keeps_predictions():
    np.testing.assert_equal(hybrid_strip([2,4],[5,9],[0.1,0.2],0),[2,4])


def test_complete_strip():
    np.testing.assert_equal(hybrid_strip([2,4],[5,9],[0.1,0.2],1),[5,9])
