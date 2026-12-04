"""Structure–density estimation and design-based sampling of forest biomass."""
import numpy as np


def _positive(values):
    values = np.asarray(values, dtype=float)
    if not np.isfinite(values).all() or np.any(values <= 0):
        raise ValueError("expected positive finite measurements")
    return values


def structure(height, cover, intercept, height_power, cover_power):
    """Allometric structural score for height in metres and cover in (0, 1]."""
    h, f = _positive(height), _positive(cover)
    if np.any(f > 1):
        raise ValueError("cover must be a fraction")
    return np.exp(intercept) * h ** height_power * f ** cover_power


def biomass(score, density):
    return _positive(score) * _positive(density)


def density_multiplier(observed, predicted, shrinkage=1.0):
    """Multiplicative correction from paired local plots, estimated on log biomass."""
    y, pred = _positive(observed), _positive(predicted)
    if y.ndim != 1 or y.shape != pred.shape or not y.size or not 0 <= shrinkage <= 1:
        raise ValueError("expected paired calibration plots and shrinkage in [0, 1]")
    return float(np.clip(np.exp(shrinkage * np.mean(np.log(y / pred))), 0.35, 3.0))


def sparse_country_rmse(frame, counts=(1, 2, 4), draws=200, seed=42):
    """Mean withheld RMSE over country-stratified draws in the original sample order."""
    rng = np.random.default_rng(seed)
    groups = [g[["observed", "predicted"]].to_numpy() for _, g in frame.groupby("country")]
    results = {}
    for k in counts:
        eligible = [g for g in groups if len(g) > k + 1]
        if k < 1 or not eligible or draws < 1:
            raise ValueError("insufficient calibration or held-out data")
        errors = []
        for _ in range(draws):
            residuals = []
            for group in eligible:
                order = rng.permutation(len(group))
                calibration, test = group[order[:k]], group[order[k:]]
                factor = density_multiplier(*calibration.T)
                residuals.extend(test[:, 1] * factor - test[:, 0])
            errors.append(np.sqrt(np.mean(np.square(residuals))))
        results[k] = float(np.mean(errors))
    return results


def srs_mean_variance(sample, population_size):
    """Cochran variance of an SRS mean using Bessel-corrected sample variance."""
    x = np.asarray(sample, dtype=float)
    if x.ndim != 1 or not np.isfinite(x).all() or not 2 <= x.size <= population_size or int(population_size) != population_size:
        raise ValueError("require at least two finite units and a valid population size")
    return float((1 - len(x) / population_size) * np.var(x, ddof=1) / len(x))


def hybrid_strip(base, measured, uncertainty, fraction):
    """Replace the highest-uncertainty fraction with airborne-structure estimates."""
    base, measured, score = map(np.asarray, (base, measured, uncertainty))
    if base.ndim != 1 or not base.size or base.shape != measured.shape or base.shape != score.shape:
        raise ValueError("each plot needs an estimate, an airborne estimate and a score")
    if not 0 <= fraction <= 1 or not all(np.isfinite(x).all() for x in (base, measured, score)):
        raise ValueError("invalid observations or strip fraction")
    selected = np.argsort(-score, kind="stable")[:round(fraction * len(base))]
    result = base.astype(float, copy=True)
    result[selected] = measured[selected]
    return result
