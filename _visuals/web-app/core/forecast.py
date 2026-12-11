"""One call that runs every forecaster on a set of input windows."""
from __future__ import annotations

import numpy as np

from . import lgbm, model


def run(models, raw, filled, last_kp, target_blocks):
    """GRU seed ensemble (Kp, interval, warning), LightGBM second opinion and the multi-task indices.

    raw (n, 180, 5) observed solar wind at the bow shock; filled (n, 180, 3) after gap filling;
    last_kp (n,) Kp of the last completed block; target_blocks (n,) start of the target block (UTC).
    Returns a dict of (n,) arrays.
    """
    raw = np.asarray(raw, dtype=np.float64)
    last_kp = np.atleast_1d(np.asarray(last_kp, dtype=np.float64))
    static = model.static_inputs(last_kp, target_blocks)
    values, masks = model.build_inputs(raw, filled)
    kp, members = models["kp"].predict(values, masks, static)
    warning, lo, hi = models["rules"].apply(kp)
    aux, _ = models["aux"].predict(values, masks, static)
    second = models["lgbm"].predict(lgbm.tabular_features(raw, last_kp, target_blocks))
    out = {f"gru_{k}": np.asarray(v, dtype=np.float64) for k, v in kp.items()}
    out.update({"gru_interval_lo": lo, "gru_interval_hi": hi, "gru_warning": np.asarray(warning, dtype=bool)})
    out.update({f"member_{seed}": np.asarray(members[seed]["kp"], dtype=np.float64) for seed in members})
    out.update({f"lgbm_{k}": np.asarray(v) for k, v in second.items()})
    out.update({k: np.asarray(aux[k], dtype=np.float64) for k in model.AUX_TARGETS})
    return out


def run_kp_only(models, raw, filled, last_kp, target_blocks):
    """The GRU seed ensemble alone (fast path for the sensitivity map)."""
    static = model.static_inputs(np.atleast_1d(np.asarray(last_kp, dtype=np.float64)), target_blocks)
    values, masks = model.build_inputs(raw, filled)
    kp, _ = models["kp"].predict(values, masks, static)
    return kp
