"""Held-out geographic groups and illustrative registry uncertainty schedules."""
import math
import numpy as np
import pandas as pd


def group_intervals(observed, predicted, scale, groups, alpha=0.1):
    """Calibrate normalized log errors outside each assessment group."""
    y, pred, sd = [np.asarray(x, dtype=float) for x in (observed, predicted, scale)]
    group = np.asarray(groups)
    if y.ndim != 1 or any(x.shape != y.shape for x in (pred, sd, group)):
        raise ValueError("expected aligned vectors")
    if not (0 < alpha < 1) or not all(np.isfinite(x).all() for x in (y, pred, sd)) or (sd < 0).any():
        raise ValueError("invalid calibration inputs")
    if pd.isna(group).any() or len(np.unique(group)) < 2:
        raise ValueError("at least two geographic groups required")
    y, pred, sd = np.maximum(y, 0.001), np.maximum(pred, 0.001), np.maximum(sd, 0.08)
    scores = np.abs(np.log(y) - np.log(pred)) / sd
    width = np.empty_like(scores)
    for name in np.unique(group):
        held = group == name
        calibration = scores[~held]
        rank = math.ceil((len(calibration) + 1) * (1 - alpha))
        quantile = np.inf if rank > len(calibration) else np.partition(calibration, rank-1)[rank-1]
        width[held] = sd[held] * quantile
    return np.exp(np.log(pred) - width), np.exp(np.log(pred) + width)


def deduction(half_width, registry):
    """Deducted fraction. Input is a relative 90% half-width on a fraction scale."""
    h = np.asarray(half_width, dtype=float)
    if np.any(h < 0) or not np.isfinite(h).all():
        raise ValueError("half-width must be finite and nonnegative")
    if registry == "TREES":
        return np.minimum(1, h * (0.524417 / 1.645006))
    if registry == "VM0047":
        return np.where(h > 1, 1, np.clip(h - 0.10, 0, 1))
    raise ValueError("unknown registry")
