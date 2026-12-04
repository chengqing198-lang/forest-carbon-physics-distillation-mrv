"""Demographic closure, canopy change and synthetic-control monitoring scenarios."""
import numpy as np
import pandas as pd
from scipy.optimize import minimize


def demographic_flux(growth, recruitment, mortality, observed):
    """Mean absolute closure error and median gross/absolute-net on nonzero-net records."""
    g, r, m, net = [np.asarray(v, dtype=float) for v in (growth, recruitment, mortality, observed)]
    if net.ndim != 1 or not net.size or any(v.shape != net.shape or not np.isfinite(v).all() for v in (g, r, m, net)):
        raise ValueError("expected aligned finite flux measurements")
    nz = net != 0
    ratio = np.median((g + r + m)[nz] / abs(net[nz])) if nz.any() else np.nan
    return float(np.mean(abs(g + r - m - net))), float(ratio)


def change_metrics(observed, predicted, years):
    y, p = np.asarray(observed, dtype=float), np.asarray(predicted, dtype=float)
    if y.ndim != 1 or y.shape != p.shape or len(y) < 2 or years <= 0 or not np.isfinite([y,p]).all():
        raise ValueError("two or more paired changes and a positive interval required")
    rmse = float(np.sqrt(np.mean((p-y)**2)))
    return dict(rmse=rmse/years, snr=float(np.std(y, ddof=1)/rmse) if rmse else np.inf,
                sign_accuracy_pct=float(100*np.mean(np.sign(p) == np.sign(y))))


def horizon_predictions(panel, years):
    """Rolling fixed-length intervals. Fit mean-height and two gap changes on other plots."""
    features = ["height_capped_mean_m", "gap_lt5", "gap_lt10"]
    cols = ["plot", "year", "agb_Mg_ha", *features]
    start = panel[cols].dropna().copy()
    end = start.copy()
    end["year"] -= years
    pairs = start.merge(end, on=["plot", "year"], suffixes=("_start", "_end"), validate="one_to_one")
    y = (pairs.agb_Mg_ha_end - pairs.agb_Mg_ha_start).to_numpy()
    x = np.column_stack([np.ones(len(pairs)), *[pairs[c+"_end"]-pairs[c+"_start"] for c in features]])
    predicted = np.empty(len(y))
    if years < 1 or pairs["plot"].nunique() < 2:
        raise ValueError("insufficient independent plots for interval")
    for plot in pairs["plot"].unique():
        hold = pairs["plot"].eq(plot)
        predicted[hold] = x[hold] @ np.linalg.lstsq(x[~hold], y[~hold], rcond=None)[0]
    return change_metrics(y, predicted, years)


def synthetic_control(pre_treated, pre_donors, post_treated, post_donors):
    """Fit nonnegative unit-sum donor weights to pre-period features only."""
    a, d, y, post = map(lambda v: np.asarray(v, dtype=float), (pre_treated, pre_donors, post_treated, post_donors))
    if d.ndim != 2 or not d.shape[1] or a.shape != (len(d),) or post.shape != (len(y), d.shape[1]):
        raise ValueError("incompatible donor histories")
    n = d.shape[1]
    fit = minimize(lambda w: np.sum((d@w-a)**2), np.full(n, 1/n), jac=lambda w: 2*d.T@(d@w-a),
                   method="SLSQP", bounds=[(0, 1)]*n, constraints=[{"type":"eq", "fun":lambda w: w.sum()-1}],
                   options={"ftol":1e-12, "maxiter":600})
    if not fit.success:
        raise ValueError(fit.message)
    return fit.x, float(np.sum(post @ fit.x-y))


def monitoring_portfolio(projects, acquisition_usd_ha, effective_plots, plot_price, retained_fraction, carbon_price=30):
    """Project-level positive-part calculation for one campaign and a refitted loss baseline."""
    if not 0 <= retained_fraction <= 1 or carbon_price <= 0 or min(acquisition_usd_ha, effective_plots, plot_price) < 0:
        raise ValueError("invalid cost or retention scenario")
    areas = projects.area_ha.to_numpy()
    lost = projects.refit_synthetic_loss_ha - projects.observed_post_loss_ha
    volume = (lost * projects.mean_field_agb_Mg_ha * 0.47 * 44/12).clip(lower=0).sum()
    cost = float(np.sum(areas*acquisition_usd_ha + effective_plots*plot_price))
    return dict(net_ha=float(lost.sum()), positive=float(volume), retained=float(volume*retained_fraction),
                cost=cost, cost_share_pct=100*cost/(volume*carbon_price) if volume else np.nan)
