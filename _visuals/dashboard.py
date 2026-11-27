"""SolarSentinel dashboard: live Kp forecast with the best model, replay of past storms, model comparison.

    uv run streamlit run _visuals/dashboard.py

This file only builds the page. All numbers come from dashboard_logic.py (same folder),
step by step explained in dashboard_explained.ipynb.
"""
import sys
from pathlib import Path

import pandas as pd
import requests
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent))   # dashboard_logic.py sits next to this file
import dashboard_logic as logic  # noqa: E402
from dashboard_logic import GIF, LEAD_MIN, STORM, TEST_YEARS, g_class  # noqa: E402

# cache: models once per server, NOAA data 5 min, replay once
load_models = st.cache_resource(logic.load_models)
live_solar_wind = st.cache_data(ttl=300)(logic.live_solar_wind)
live_kp = st.cache_data(ttl=300)(logic.live_kp)


@st.cache_data(show_spinner="Building the replay data (about 20 s)...")
def replay_data() -> pd.DataFrame:
    return logic.replay_data(load_models())


st.set_page_config(page_title="SolarSentinel", page_icon="☀️", layout="wide")
st.title("☀️ SolarSentinel · geomagnetic storm forecast")

results = logic.load_results()
models = load_models()
ranked = logic.ranked_models(results, models)
best = ranked[0]
st.caption(f"Target: Kp of the 3-hour block that starts {LEAD_MIN} min after the issue time · "
           f"storm = Kp ≥ {STORM:g} · best model (lowest RMSE in `_models/results.csv`): **{best}**")

tab_live, tab_replay, tab_models, tab_about = st.tabs(["Live forecast", "Replay past storms", "Model comparison", "About the project"])

with tab_live:
    try:
        sw, kp = live_solar_wind(), live_kp()
    except requests.RequestException as e:
        st.error(f"NOAA data not reachable: {e}")
        st.stop()
    f = logic.live_forecast(sw, kp, models, ranked)
    preds, now, coverage = f["preds"], f["now"], f["coverage"]

    st.subheader(f"Forecast for {f['target_start']:%Y-%m-%d %H:%M}–{f['target_start'] + pd.Timedelta(hours=3):%H:%M} UTC")
    if coverage < 0.5:
        st.warning(f"Stale data: only {coverage:.0%} of the last 3 h have Bz. No reliable forecast (ADR-007).")
    cols = st.columns(len(preds) + 1)
    for c, (name, p) in zip(cols, preds.items()):
        c.metric(("⭐ " if name == best else "") + name, f"Kp {p:.1f} · {g_class(p)}")
    cols[-1].metric("Last completed Kp (NOAA)", f"{f['row'][logic.KP_INPUT].iloc[0]:.2f}",
                    help=f"block starting {f['last_kp_block']:%Y-%m-%d %H:%M} UTC" if f["last_kp_block"] is not None else None)
    if preds[best] >= STORM:
        st.error(f"⚠️ Storm warning: {best} expects Kp {preds[best]:.1f} ({g_class(preds[best])}).")
    else:
        st.success(f"No storm expected: {best} says Kp {preds[best]:.1f}.")
    st.caption(f"Solar wind: NOAA real-time, newest minute {now:%Y-%m-%d %H:%M} UTC, 3 h coverage {coverage:.0%}. "
               "Shortcut: L1 data is not yet shifted to the bow shock (missing issue M), so the real lead time is "
               "about 30–60 min longer than shown.")

    c1, c2 = st.columns(2)
    last = sw[sw.index > now - pd.Timedelta(hours=24)]
    c1.markdown("**Bz (GSM) last 24 h** · south (negative) drives storms")
    c1.line_chart(last["bz_gsm"], height=220)
    c2.markdown("**Solar wind speed last 24 h** (km/s)")
    c2.line_chart(last["speed"], height=220)
    st.markdown("**Kp, last 7 days (NOAA)**")
    st.bar_chart(kp, height=200)

with tab_replay:
    st.markdown(f"How the models would have forecast the **test years {', '.join(map(str, TEST_YEARS))}** "
                "(never used for training). Pick a window around a storm.")
    test = replay_data()
    storms = test.loc[test["target"] >= STORM].index
    default = test["target"].idxmax()            # start at the strongest storm of the test years
    c1, c2 = st.columns(2)
    start = c1.date_input("From", default.date() - pd.Timedelta(days=2),
                          min_value=test.index.min().date(), max_value=test.index.max().date())
    days = c2.slider("Days", 2, 30, 7)
    win = test.loc[str(start):str(pd.Timestamp(start) + pd.Timedelta(days=days))]
    if win.empty:
        st.info("No blocks in this window (data gap). Pick another date.")
    else:
        st.line_chart(win[["target", *ranked]].rename(columns={"target": "actual Kp"}), height=320)
        hit = win[win["target"] >= STORM]
        st.caption(f"{len(win)} blocks, {len(hit)} storm blocks. Storm days in the test years: "
                   + ", ".join(sorted({f'{t:%Y-%m-%d}' for t in storms})[:15]) + (" …" if len(storms) > 15 else ""))

with tab_models:
    if results.empty:
        st.info("No results yet. Run the notebooks in `_models/`.")
    else:
        st.markdown("From `_models/results.csv`, written by every model notebook via `save_result` (sorted by RMSE).")
        st.dataframe(results[["model", "owner", "rmse", "mae", "r2", "storm_recall", "storm_precision", "storm_f2",
                              "n_test", "test_years", "notes", "updated"]], hide_index=True)
        st.bar_chart(results.set_index("model")[["rmse", "storm_f2"]], horizontal=True, stack=False)
        st.caption("Draft: 4 cleaned years only (train 2003 + 2024, test 2022 + 1989). Real split after Mon 30.11. (ADR-002).")

with tab_about:
    c1, c2 = st.columns([3, 2])
    if GIF.exists():
        c1.image(str(GIF), caption="What a solar storm does to Earth: Sun → L1 → Earth (_visuals/animation)")
    c2.markdown("""
**SolarSentinel** warns of geomagnetic storms before they hit Earth.

- A satellite at **L1**, 1.5 million km towards the Sun, measures the solar wind about **30–60 min** before it reaches Earth.
- Our models read the last 30 min and 3 h of solar wind and forecast the **Kp index** (0–9) of the next 3-hour block.
- **Kp ≥ 5** is a storm (G1–G5): risk for power grids, satellites and GPS, and a chance to see the aurora.
- Every model must beat **persistence** ("same as the last block"). Comparison metric: **RMSE**, storm metrics: recall and F2.

Team: Alex · Nooshin · Karl. Material: `_visuals/`. Decisions: `ADR.md`.
""")
