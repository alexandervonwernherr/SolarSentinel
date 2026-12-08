"""Shared pieces of the pages: cached evaluation data, figure display, selectors, downloads and headings.

No model code here; the pages call the core modules and show their figures with these helpers.
"""
from __future__ import annotations

import hashlib
import io
import json

import numpy as np
import pandas as pd
import streamlit as st

from . import assets, theme, trackrecord

EVALUATION_DIR = assets.DATA_DIR / "evaluation"
DEFAULT_FORECASTS = ["GRU, seed ensemble", "LightGBM", "TCN", "Chronos-2, with covariates, fine-tuned"]
MAX_SELECTED = 6
PLOT_CONFIG = {"displaylogo": False, "toImageButtonOptions": {"format": "png", "scale": 2}}


@st.cache_resource(show_spinner="Checking the evaluation files...")
def verify_evaluation():
    """SHA-256 of the evaluation files against manifest_evaluation.json (raises with the files that differ)."""
    manifest = json.loads((EVALUATION_DIR / "manifest_evaluation.json").read_text(encoding="utf-8"))
    bad = [relative for relative, entry in manifest["files"].items()
           if not (assets.APP_DIR / relative).is_file()
           or hashlib.sha256((assets.APP_DIR / relative).read_bytes()).hexdigest() != entry["sha256"]]
    if bad:
        raise RuntimeError(f"These evaluation files differ from manifest_evaluation.json: {', '.join(bad)}")
    return manifest


@st.cache_data(show_spinner="Loading the 17,015 forecasts of the final comparison...")
def evaluation():
    """All forecasts of the test period 2021-2025 and the holdout year 2026, with the observed Kp."""
    verify_evaluation()
    return pd.read_parquet(EVALUATION_DIR / "forecasts_test_holdout.parquet")


@st.cache_data(show_spinner=False)
def forecast_keys():
    """Label of every forecast -> column key in the evaluation file."""
    verify_evaluation()
    return json.loads((EVALUATION_DIR / "forecasts.json").read_text(encoding="utf-8"))["forecasts"]


@st.cache_data(show_spinner=False)
def hp30_events():
    verify_evaluation()
    return pd.read_csv(EVALUATION_DIR / "hp30_events.csv")


@st.cache_data(show_spinner=False)
def nowcast_bootstrap():
    verify_evaluation()
    return pd.read_parquet(EVALUATION_DIR / "nowcast_bootstrap.parquet")


@st.cache_data(show_spinner=False)
def past_forecasts():
    """Past forecasts of the GRU seed ensemble for the track record."""
    return trackrecord.past_forecasts(evaluation())


def show(figure, key=None):
    """A figure at its designed width (fixed-width figures are not stretched), with PNG download in its toolbar."""
    width = "content" if figure.layout.width else "stretch"
    st.plotly_chart(figure, width=width, config=PLOT_CONFIG, key=key)


def choose_forecasts(names, key, default=DEFAULT_FORECASTS, label="Forecasts to compare (up to six)"):
    """Multiselect of forecasts; the first two (GRU ensemble and LightGBM) keep their colours everywhere."""
    chosen = st.multiselect(label, names, default=[n for n in default if n in names], max_selections=MAX_SELECTED,
                            key=key, help="The others are drawn in grey. The GRU seed ensemble is always blue and "
                                          "LightGBM always orange.")
    return chosen or [names[0]]


def csv_bytes(table):
    buffer = io.StringIO()
    table.to_csv(buffer, index=not isinstance(table.index, pd.RangeIndex))
    return buffer.getvalue().encode("utf-8")


def download_table(table, label, file_name, key):
    """Download button for a table as CSV (UTF-8, comma separated)."""
    st.download_button(label, csv_bytes(table), file_name=file_name, mime="text/csv", key=key,
                       icon=":material/download:")


def download_json(data, label, file_name, key):
    """Download button for a dictionary as JSON (numbers and times written as text where needed)."""
    def plain(value):
        if isinstance(value, (pd.Timestamp, np.datetime64)):
            return pd.Timestamp(value).isoformat()
        if isinstance(value, (np.floating, np.integer)):
            return value.item()
        if isinstance(value, np.bool_):
            return bool(value)
        return str(value)
    st.download_button(label, json.dumps(data, indent=2, default=plain).encode("utf-8"), file_name=file_name,
                       mime="application/json", key=key, icon=":material/download:")


def page_header(title, subtitle):
    """The coloured header band of a page (emblem, title, short description)."""
    st.html(theme.page_header(title, subtitle))


def section(title, caption=None):
    """A section title with the Sun-to-aurora bar, and an optional one-line explanation under it."""
    st.html(theme.section_header(title, caption))
