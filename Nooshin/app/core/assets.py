"""Files of the app: checksum verification against manifest.json and cached loaders.

Every number the app shows comes from these files (written and checked in Notebook 08).
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

from . import lgbm, model

APP_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = APP_DIR / "data"
FINDINGS_DIR = DATA_DIR / "findings"


@st.cache_resource(show_spinner="Checking the app's data files...")
def verify_manifest():
    """SHA-256 of every recorded file; returns the manifest or raises with the files that differ."""
    manifest = json.loads((APP_DIR / "manifest.json").read_text(encoding="utf-8"))
    bad = []
    for relative, entry in manifest["files"].items():
        path = APP_DIR / relative
        if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest() != entry["sha256"]:
            bad.append(relative)
    if bad:
        raise RuntimeError(f"These app files differ from manifest.json: {', '.join(bad)}")
    return manifest


def read_json(relative):
    return json.loads((APP_DIR / relative).read_text(encoding="utf-8"))


@st.cache_resource(show_spinner=False)
def models():
    """Kp ensemble, auxiliary-index ensemble, rules and the LightGBM second opinion."""
    return {"kp": model.GRUEnsemble.load(model.MODEL_DIR, kind="single_target"),
            "aux": model.GRUEnsemble.load(model.MODEL_DIR, kind="multi_task"),
            "rules": model.EnsembleRules.load(model.MODEL_DIR),
            "lgbm": lgbm.LightGBMForecaster.load(lgbm.LGBM_DIR)}


@st.cache_data(show_spinner=False)
def replay_forecasts():
    return pd.read_parquet(DATA_DIR / "replay_forecasts.parquet")


@st.cache_data(show_spinner=False)
def replay_solar_wind():
    return pd.read_parquet(DATA_DIR / "replay_solar_wind_5min.parquet")


@st.cache_data(show_spinner=False)
def history_forecasts():
    return pd.read_parquet(DATA_DIR / "history_forecasts.parquet")


@st.cache_data(show_spinner=False)
def history_solar_wind():
    return pd.read_parquet(DATA_DIR / "history_solar_wind_5min.parquet")


@st.cache_data(show_spinner=False)
def storm_events():
    events = pd.read_csv(DATA_DIR / "storm_events.csv")
    events["onset_utc"] = pd.to_datetime(events["onset_utc"], utc=True)
    return events


@st.cache_data(show_spinner=False)
def featured_storms():
    return read_json("data/featured_storms.json")


@st.cache_data(show_spinner=False)
def historic_storms():
    return read_json("data/historic_storms.json")


@st.cache_data(show_spinner=False)
def scenario_reference():
    return read_json("data/scenario_reference.json")


@st.cache_data(show_spinner=False)
def scenario_windows():
    with np.load(DATA_DIR / "scenario_windows.npz", allow_pickle=False) as data:
        return {k: data[k] for k in data.files}


@st.cache_data(show_spinner=False)
def finding(name):
    """One table of data/findings/ (Notebook 07 tables, copied byte for byte, and the Notebook 08 index scores)."""
    return pd.read_csv(FINDINGS_DIR / f"{name}.csv")
