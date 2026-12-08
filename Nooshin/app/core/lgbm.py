"""LightGBM second opinion: the 68 tabular features of Notebook 03 and the five boosters of Notebook 04.

The features are computed exactly as in Notebook 03 (from original observations only, no gap
filling); Notebook 08 checks them against every stored test feature and the boosters against
every stored Notebook 04 forecast.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

from . import model

FEATURE_WINDOWS = {"30min": 30, "3h": 180}
MIN_SUPPORT = 0.5                 # a statistic needs at least half of its window observed
EARTH_RADIUS_M = 6.371e6
L0_M = 7 * EARTH_RADIUS_M         # Akasofu (1981) scale length
MU0_FACTOR = 1.0e7                # 4*pi/mu0 in SI units
LGBM_DIR = model.MODEL_DIR / "lightgbm"
BOOSTERS = ("kp_regression", "kp_quantile_10", "kp_quantile_50", "kp_quantile_90", "storm_classifier")


def window_features(windows):
    """Physical window features of Notebook 03 from (n, 180, 5) windows in model.RAW_CHANNELS order."""
    if windows.ndim != 3 or windows.shape[1:] != (model.WINDOW, len(model.RAW_CHANNELS)):
        raise ValueError(f"Unexpected window shape {windows.shape}.")
    x = windows.astype(np.float64)
    bz, v, n_p, by, b = (x[:, :, model.RAW_CHANNELS.index(c)] for c in
                         ["bz_gsm", "speed", "density", "by_gsm", "b_mag"])
    bt = np.hypot(by, bz)
    theta = np.arctan2(by, bz)
    half_sin = np.abs(np.sin(theta / 2))
    derived = {
        "bz_gsm": bz, "speed": v, "density": n_p, "b_mag": b, "by_gsm": by, "bt": bt,
        "pressure": 2e-6 * n_p * v ** 2,
        "newell": v ** (4 / 3) * bt ** (2 / 3) * half_sin ** (8 / 3),
        "kan_lee": 1e-3 * v * bt * half_sin ** 2,
        "akasofu": MU0_FACTOR * (v * 1e3) * (b * 1e-9) ** 2 * half_sin ** 4 * L0_M ** 2 / 1e9,
        "vbs": 1e-3 * v * np.maximum(-bz, 0.0),
    }
    out = {}
    for w_name, length in FEATURE_WINDOWS.items():
        part = slice(model.WINDOW - length, model.WINDOW)
        need = math.ceil(MIN_SUPPORT * length)

        def stats(values):
            values = values[:, part]
            ok = np.isfinite(values)
            count = ok.sum(axis=1)
            enough = count >= need
            safe = np.where(ok, values, 0.0)
            mean = safe.sum(axis=1) / np.maximum(count, 1)
            dev = np.where(ok, values - mean[:, None], 0.0)
            std = np.sqrt((dev ** 2).sum(axis=1) / np.maximum(count - 1, 1))
            vmin = np.where(ok, values, np.inf).min(axis=1)
            vmax = np.where(ok, values, -np.inf).max(axis=1)
            mask = lambda a: np.where(enough, a, np.nan)  # noqa: E731
            return {"mean": mask(mean), "std": mask(std), "min": mask(vmin),
                    "max": mask(vmax), "count": count, "enough": enough}

        s = {name: stats(values) for name, values in derived.items()}
        bz_part = bz[:, part]
        bz_ok = np.isfinite(bz_part)
        south = bz_ok & (bz_part < 0)
        run = np.zeros(len(x), dtype=np.int32)
        longest = np.zeros(len(x), dtype=np.int32)
        for k in range(length):
            run = np.where(south[:, k], run + 1, 0)
            longest = np.maximum(longest, run)
        enough_bz = s["bz_gsm"]["enough"]
        out.update({
            f"bz_gsm_mean_{w_name}": s["bz_gsm"]["mean"], f"bz_gsm_min_{w_name}": s["bz_gsm"]["min"],
            f"bz_gsm_std_{w_name}": s["bz_gsm"]["std"],
            f"bz_gsm_minutes_south_{w_name}": np.where(enough_bz, south.sum(axis=1), np.nan),
            f"bz_gsm_longest_south_run_{w_name}": np.where(enough_bz, longest, np.nan),
            f"speed_mean_{w_name}": s["speed"]["mean"], f"speed_max_{w_name}": s["speed"]["max"],
            f"speed_std_{w_name}": s["speed"]["std"],
            f"density_mean_{w_name}": s["density"]["mean"], f"density_max_{w_name}": s["density"]["max"],
            f"density_std_{w_name}": s["density"]["std"],
            f"pressure_mean_{w_name}": s["pressure"]["mean"], f"pressure_max_{w_name}": s["pressure"]["max"],
            f"b_mag_mean_{w_name}": s["b_mag"]["mean"], f"b_mag_max_{w_name}": s["b_mag"]["max"],
            f"newell_mean_{w_name}": s["newell"]["mean"], f"newell_max_{w_name}": s["newell"]["max"],
            f"newell_sum_{w_name}": s["newell"]["mean"] * length,
            f"coverage_share_{w_name}": bz_ok.sum(axis=1) / length,
            f"by_gsm_mean_{w_name}": s["by_gsm"]["mean"], f"by_gsm_std_{w_name}": s["by_gsm"]["std"],
            f"bt_mean_{w_name}": s["bt"]["mean"],
            f"kan_lee_mean_{w_name}": s["kan_lee"]["mean"], f"kan_lee_max_{w_name}": s["kan_lee"]["max"],
            f"akasofu_mean_{w_name}": s["akasofu"]["mean"], f"akasofu_max_{w_name}": s["akasofu"]["max"],
            f"vbs_mean_{w_name}": s["vbs"]["mean"], f"vbs_max_{w_name}": s["vbs"]["max"],
            f"plasma_coverage_share_{w_name}": np.isfinite(v[:, part]).sum(axis=1) / length,
        })
    return pd.DataFrame(out)


def availability_features(raw):
    """Joint observed minutes, age of the last joint observation and of the last Bz, speed, density."""
    raw = np.asarray(raw, dtype=np.float32)
    avail = model.availability(raw)
    observed = np.isfinite(raw)
    last = np.where(observed.any(axis=1), (raw.shape[1] - 1) - np.argmax(observed[:, ::-1, :], axis=1), -1)
    age = np.where(last >= 0, (raw.shape[1] - 1) - last, np.nan)
    return pd.DataFrame({"joint_observed_minutes": avail["joint_observed_minutes"],
                         "joint_age_minutes": avail["joint_age_minutes"],
                         **{f"age_minutes_{c}": age[:, model.RAW_CHANNELS.index(c)]
                            for c in ["bz_gsm", "speed", "density"]}})


def tabular_features(raw, last_kp, target_block_utc):
    """All features of Notebook 03 for the given windows (column order: Notebook 04 handoff)."""
    calendar = model.calendar_inputs(target_block_utc)              # float64, as in Notebook 03
    frame = window_features(np.asarray(raw))
    frame["kp_last_completed_block"] = np.atleast_1d(np.asarray(last_kp, dtype=np.float64))
    for i, name in enumerate(["season_sin", "season_cos", "ut_sin", "ut_cos"]):
        frame[name] = calendar[:, i]
    return pd.concat([frame, availability_features(raw)], axis=1)


def _build_interval(lo, med, hi, margin):
    return np.minimum(np.clip(lo - margin, 0, 9), med), np.maximum(np.clip(hi + margin, 0, 9), med)


class LightGBMForecaster:
    """The five Notebook 04 boosters with their interval margin and warning threshold."""

    def __init__(self, boosters, card):
        self.boosters, self.card = boosters, card
        self.features = list(card["features"])
        self.margin = float(card["interval"]["global_margin_kp"])
        self.threshold = float(card["warning"]["threshold"])

    @classmethod
    def load(cls, folder=LGBM_DIR):
        import lightgbm                                    # imported here: only this forecaster needs it
        folder = Path(folder)
        card = json.loads((folder / "lightgbm_card.json").read_text(encoding="utf-8"))
        boosters = {name: lightgbm.Booster(model_file=str(folder / f"{name}.txt")) for name in BOOSTERS}
        for name, booster in boosters.items():
            if booster.feature_name() != card["features"]:
                raise ValueError(f"{name}: the booster expects different features than the card lists.")
        return cls(boosters, card)

    def predict(self, frame):
        X = frame[self.features].to_numpy(dtype=np.float64)
        kp = np.clip(self.boosters["kp_regression"].predict(X), 0, 9)
        q = np.clip(np.sort(np.column_stack([self.boosters[f"kp_quantile_{p}"].predict(X)
                                             for p in ("10", "50", "90")]), axis=1), 0, 9)
        lo, hi = _build_interval(q[:, 0], q[:, 1], q[:, 2], self.margin)
        return {"kp": kp, "q10": q[:, 0], "q50": q[:, 1], "q90": q[:, 2],
                "storm_probability": self.boosters["storm_classifier"].predict(X),
                "interval_lo": lo, "interval_hi": hi, "warning": q[:, 2] >= self.threshold}
