"""Everything the dashboard computes, without Streamlit. Used by dashboard.py and dashboard_explained.ipynb (both in _visuals/).

dashboard.py only builds the page (st.* calls). This file fetches data, builds features and predicts,
so the notebook and the dashboard always show the same numbers.
"""
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import requests

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "_models"))
from helper import (KP_INPUT, LEAD_MIN, RESULTS, STORM, TEST_YEARS, features, load_clean,  # noqa: E402
                    make_dataset, window_features)

GIF = ROOT / "_visuals" / "animation" / "storm_impact.gif"
NOAA = "https://services.swpc.noaa.gov"


def newell_kp(d: pd.DataFrame) -> pd.Series:
    """Newell 2008, published coefficients, 3 h window before the issue time (00_newell_model.ipynb)."""
    visc = np.sqrt(d["density_mean_3h"]) * d["speed_mean_3h"] ** 2
    return (0.05 + 2.224e-4 * d["newell_mean_3h"] + 2.844e-6 * visc).clip(0, 9).fillna(d[KP_INPUT])


def load_models() -> dict:
    """Model name as in results.csv -> function(feature table) -> predicted Kp."""
    models = {"Persistence": lambda d: d[KP_INPUT], "Newell 2008 (physics)": newell_kp}
    lgbm = ROOT / "_models" / "01_lightgbm_model.joblib"
    if lgbm.exists():
        m = joblib.load(lgbm)
        models["LightGBM"] = lambda d: pd.Series(m.predict(features(d)).clip(0, 9), index=d.index)
    return models


def load_results() -> pd.DataFrame:
    return pd.read_csv(RESULTS).sort_values("rmse") if RESULTS.exists() else pd.DataFrame()


def ranked_models(results: pd.DataFrame, models: dict) -> list[str]:
    """Models with a result, best (lowest RMSE) first (ADR-003)."""
    return [m for m in results["model"] if m in models] if len(results) else list(models)


def g_class(kp: float) -> str:
    """NOAA storm scale: Kp 5 = G1 ... Kp 9 = G5."""
    return f"G{int(np.clip(np.floor(kp) - 4, 0, 5))}" if kp == kp else "–"


def live_solar_wind() -> pd.DataFrame:
    """NOAA real-time solar wind (DSCOVR/ACE at L1), 1 minute, renamed to the OMNI columns of feature set v1."""
    def get(kind):
        d = pd.DataFrame(requests.get(f"{NOAA}/json/rtsw/rtsw_{kind}_1m.json", timeout=30).json())
        d = d[d["active"]]
        return d.assign(time=pd.to_datetime(d["time_tag"])).set_index("time").sort_index()
    mag, wind = get("mag"), get("wind")
    df = mag[["bt", "bx_gsm", "by_gsm", "bz_gsm"]].rename(columns={"bt": "b_mag"}).join(
        wind[["proton_speed", "proton_density", "proton_temperature"]].rename(
            columns={"proton_speed": "speed", "proton_density": "density", "proton_temperature": "proton_temp"}),
        how="outer").astype(float)
    df = df[~df.index.duplicated()]
    df["pressure"] = 1.6726e-6 * df["density"] * df["speed"] ** 2      # nPa, same as OMNI word 28
    df["e_field"] = -df["speed"] * df["bz_gsm"] * 1e-3                  # mV/m, same as OMNI word 29
    return df


def live_kp() -> pd.Series:
    """NOAA planetary Kp, 3-hour blocks, last 7 days."""
    d = pd.DataFrame(requests.get(f"{NOAA}/products/noaa-planetary-k-index.json", timeout=30).json())
    return d.assign(time=pd.to_datetime(d["time_tag"])).set_index("time")["Kp"].astype(float)


def live_forecast(sw: pd.DataFrame, kp: pd.Series, models: dict, ranked: list[str]) -> dict:
    """Features at the newest minute (= issue time) and one prediction per model."""
    now = sw.index.max()
    row = window_features(sw, pd.DatetimeIndex([now]))
    completed = kp[kp.index + pd.Timedelta(hours=3) <= now]          # only blocks that are over (ADR-004 rule 3)
    row[KP_INPUT] = completed.iloc[-1] if len(completed) else np.nan
    return {
        "now": now,
        "target_start": (now + pd.Timedelta(minutes=LEAD_MIN)).floor("3h"),
        "row": row,
        "last_kp_block": completed.index[-1] if len(completed) else None,
        "coverage": float(row["coverage_share_3h"].iloc[0]),
        "preds": {name: float(np.asarray(models[name](row))[0]) for name in ranked},
    }


def replay_data(models: dict) -> pd.DataFrame:
    """Test years with the true target and one prediction column per model."""
    data = make_dataset(load_clean())
    test = data[data["year"].isin(TEST_YEARS)].copy()
    for name, f in models.items():
        test[name] = np.asarray(f(test))
    return test


__all__ = ["GIF", "KP_INPUT", "LEAD_MIN", "STORM", "TEST_YEARS", "g_class", "live_forecast", "live_kp",
           "live_solar_wind", "load_models", "load_results", "newell_kp", "ranked_models", "replay_data"]
