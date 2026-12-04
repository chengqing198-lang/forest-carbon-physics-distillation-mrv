"""Non-dominated monitoring designs and study-cluster cost perturbations."""
import numpy as np


def nondominated(cost, certainty):
    """Keep exact ties. Minimize cost and maximize certainty, allowing batches of costs."""
    cost, certainty = np.asarray(cost, dtype=float), np.asarray(certainty, dtype=float)
    if certainty.ndim != 1 or not certainty.size or cost.ndim not in (1, 2) or cost.shape[-1] != certainty.size:
        raise ValueError("one certainty per design is required")
    if not np.isfinite(cost).all() or not np.isfinite(certainty).all() or (cost < 0).any():
        raise ValueError("invalid cost or certainty")
    matrix = np.atleast_2d(cost)
    keep = np.zeros(matrix.shape, dtype=bool)
    best = np.full(len(matrix), np.inf)
    for level in np.unique(certainty)[::-1]:
        at = certainty == level
        current = matrix[:, at]
        lowest = current.min(axis=1)
        keep[:, at] = (current == lowest[:, None]) & (current < best[:, None])
        best = np.minimum(lowest, best)
    return keep[0] if cost.ndim == 1 else keep


def frontier_cost(cost, certainty, target):
    """Linear cost at equal certainty, clamped to the observed end knots."""
    c, q = np.asarray(cost), np.asarray(certainty)
    knots = nondominated(c, q)
    levels, indices = np.unique(q[knots], return_index=True)
    return np.interp(target, levels, c[knots][indices])


def _study_medians(frame, draws, rng):
    blocks = [g.MRV_perha.to_numpy() for _, g in frame.groupby("id")]
    if not blocks:
        raise ValueError("no positive observations in cost stratum")
    picks = rng.integers(len(blocks), size=(draws, len(blocks)))
    return np.array([np.median(np.concatenate([blocks[i] for i in pick])) for pick in picks]) / frame.MRV_perha.median()


def bootstrap_costs(designs, observations, area=1000, draws=2000, seed=61804):
    """Draw whole studies for plot labor, then correlated acquisition costs by family."""
    if area <= 0 or draws < 1:
        raise ValueError("area and draws must be positive")
    rng = np.random.default_rng(seed)
    obs = observations[observations.MRV_perha.gt(0)]
    labor = _study_medians(obs[obs.monitoring_system.eq("field_assesment")], draws, rng)
    acquisition = _study_medians(obs, draws, rng)
    family = designs.acquisition_order.to_numpy()
    shocks = {f: rng.choice(acquisition, size=draws) for f in np.unique(family)}
    fixed = designs.fixed_usd_ha.to_numpy() * np.column_stack([shocks[f] for f in family])
    plot_bill = designs.plot_cost_usd.to_numpy() * designs.expected_effective_plots.fillna(0).to_numpy()
    return fixed + labor[:, None] * plot_bill / area
