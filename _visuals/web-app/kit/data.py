"""Shared, cached data of the live pages (Now, Aurora, Why, mobile): one fetch per 5 minutes for all of them.

The computations are the ones of the original live page; this module only gathers them in one place.
"""
import logging

import numpy as np
import pandas as pd
import requests
import streamlit as st

from core import assets, explain, forecast, live, swpc, theme

SDO = "https://sdo.gsfc.nasa.gov/assets/img/latest"   # latest images of NASA's Solar Dynamics Observatory


def bucket(minutes=5):
    """Current time floored to `minutes`: renews the caches below once per bucket."""
    return pd.Timestamp.now(tz="UTC").floor(f"{minutes}min")


@st.cache_data(ttl=300, show_spinner="Fetching the real-time solar wind and the Kp nowcast...")
def live_state(when):
    """Real-time solar wind at L1 shifted to Earth, Kp nowcast and the forecasts of the last 24 hours.

    `when` (a 5-minute bucket) is part of the cache key, so all pages share one fetch per bucket.
    """
    session = requests.Session()
    fetched_at = pd.Timestamp.now(tz="UTC").floor("s")
    l1, position = live.fetch_l1(session)
    kp_nowcast = live.fetch_kp_nowcast(session)
    bow_shock, delay = live.propagate_to_bow_shock(l1, position["x_gse_km"])
    windows = [live.build_window(bow_shock, kp_nowcast, b) for b in live.recent_target_blocks(bow_shock, 24)]
    ready = [w for w in windows if w["can_forecast"]]
    results = {}
    if ready:
        out = forecast.run(assets.models(), np.concatenate([w["raw"] for w in ready]),
                           np.concatenate([w["filled"] for w in ready]), [w["last_kp"] for w in ready],
                           [w["target_block_utc"] for w in ready])
        for i, w in enumerate(ready):
            results[w["target_block_utc"]] = {k: v[i] for k, v in out.items()}
    return {"fetched_at": fetched_at, "position": position, "kp_nowcast": kp_nowcast, "bow_shock": bow_shock,
            "delay": delay, "windows": windows, "results": results}


@st.cache_data(ttl=1800, show_spinner="Fetching the official NOAA SWPC 3-day forecast...")
def swpc_state(when):
    return swpc.fetch_three_day(requests.Session())


@st.cache_data(show_spinner="Explaining the forecast...")
def explanation(raw, filled, last_kp, target_block):
    ensemble = assets.models()["kp"]
    return (explain.attribution(ensemble, raw, filled, last_kp, target_block),
            explain.occlusion_in_time(ensemble, raw, filled, last_kp, target_block))


def current():
    """The forecast to show now, or ``(None, message)`` when there is none.

    Returns ``(fc, note)``: ``fc`` is a dict with the shown window and its results, ``note`` an optional remark
    (e.g. that an older block is shown because the newest one lacks data).
    """
    try:
        state = live_state(bucket())
    except live.LiveDataError as error:
        return None, f"Real-time data are not available right now ({error})."
    except Exception as error:   # a malformed feed must not turn the live pages into a traceback
        logging.getLogger(__name__).exception("live forecast failed")
        return None, f"The live forecast could not be computed right now ({type(error).__name__})."
    windows, results = state["windows"], state["results"]
    if not windows:
        return None, "The real-time solar wind does not yet cover a full 3-hour window."
    latest = windows[-1]
    shown = latest if latest["can_forecast"] else next((w for w in reversed(windows) if w["can_forecast"]), None)
    if shown is None:
        return None, "None of the 3-hour blocks of the last 24 hours had enough real-time data for a forecast."
    note = None
    if shown is not latest:
        note = (f"The block from {latest['target_block_utc']:%H:%M} UTC cannot be forecast yet: the satellite has "
                f"not sent enough complete minutes. Shown is the latest block with a forecast.")
    r = results[shown["target_block_utc"]]
    start = shown["target_block_utc"]
    kp, lo, hi = float(r["gru_kp"]), float(r["gru_interval_lo"]), float(r["gru_interval_hi"])
    g, words = theme.g_class(kp)
    fc = {"state": state, "window": shown, "r": r, "start": start, "end": start + pd.Timedelta(hours=3),
          "kp": kp, "lo": lo, "hi": hi, "quantiles": (float(r["gru_q10"]), float(r["gru_q50"]), float(r["gru_q90"])),
          "probability": float(r["gru_storm_probability"]), "warning": bool(r["gru_warning"]),
          "g": g, "g_words": words, "now": state["fetched_at"],
          "delay_min": float(state["delay"].dropna().iloc[-1]) if state["delay"].notna().any() else float("nan"), "source": state["position"]["source"],
          "distance_mkm": state["position"]["x_gse_km"] / 1e6}
    return fc, note


def blocks_24h(fc):
    """Kp nowcast and forecasts per block, last 24 hours plus the 24 hours before (for ``charts.kp_timeline``)."""
    state = fc["state"]
    windows, results, kp_nowcast = state["windows"], state["results"], state["kp_nowcast"]
    rows = []
    for w in windows:
        res = results.get(w["target_block_utc"])
        rows.append({"target_block_utc": w["target_block_utc"],
                     "observed_kp": kp_nowcast.get(w["target_block_utc"], np.nan),
                     **({k: res[k] for k in ["gru_kp", "gru_interval_lo", "gru_interval_hi", "gru_warning", "lgbm_kp"]}
                        if res else {})})
    blocks = pd.DataFrame(rows)
    earlier = kp_nowcast[(kp_nowcast.index >= blocks["target_block_utc"].min() - pd.Timedelta(hours=24))
                         & (~kp_nowcast.index.isin(blocks["target_block_utc"]))].dropna()
    blocks = pd.concat([pd.DataFrame({"target_block_utc": earlier.index, "observed_kp": earlier.to_numpy()}), blocks],
                       ignore_index=True)
    for column in ["gru_kp", "gru_interval_lo", "gru_interval_hi", "lgbm_kp"]:
        if column not in blocks:
            blocks[column] = np.nan
    return blocks


def solar_wind_24h(fc):
    """Solar wind at Earth's bow shock, last 24 hours, with a ``time_utc`` column (for ``charts.solar_wind_figures``)."""
    sw = fc["state"]["bow_shock"].reset_index(names="time_utc")
    start = min(sw["time_utc"].max() - pd.Timedelta(hours=24), input_window(fc)[0])   # an older shown block stays inside
    return sw[sw["time_utc"] >= start]


def input_window(fc):
    """(start, end) of the 180 minutes the shown forecast is based on."""
    end = fc["window"]["issue_minute_utc"]
    return end - pd.Timedelta(minutes=179), end
