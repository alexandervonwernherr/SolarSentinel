"""SolarSentinel dashboard: Kp forecast for the 3-hour block that starts about one hour from now.

    uv run streamlit run _visuals/dashboard/app.py

This file only draws the page; every number comes from model.py in the same folder.
Tabs: Live · What if? · Replay · Data.
"""
import sys
from pathlib import Path

import altair as alt
import numpy as np
import pandas as pd
import requests
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent))   # model.py sits next to this file
import model  # noqa: E402

STORM = 4.67                      # Kp >= 5- is a storm (NOAA G1)
UTC = alt.Scale(type="utc")       # show UTC, not the browser's time zone
BLUE, ORANGE, RED, TEAL = "#6fa8dc", "#e0a43a", "#c8382c", "#4fb3a9"

st.set_page_config(page_title="SolarSentinel", page_icon=":material/wb_sunny:", layout="wide")
ens = st.cache_resource(model.load_ensemble)()     # GRU seed ensemble, loaded once
lgbm = st.cache_resource(model.load_lgbm)()        # LightGBM, loaded once


@st.cache_data(ttl=60)
def live():
    """At most once a minute: fetch NOAA, append to the ring buffer on disk, forecast with both models."""
    sw, kp = model.fetch_live()
    f = model.live_forecast(ens, sw, kp)
    g = model.predict_lgbm(lgbm, f["window"].to_numpy()[None], [f["last_kp"]], [f["target"]])
    return sw, kp, f, {k: v[0] for k, v in g.items()}


@st.cache_data
def archive():
    a, rows = model.load_split("test")
    return a["raw"], rows


def g_class(kp):
    """NOAA storm scale: Kp 5- = G1 ... Kp 9 = G5."""
    return "quiet" if kp < STORM else f"G{int(min(5, max(1, round(kp) - 4)))}"


def storm_line():
    return alt.Chart(pd.DataFrame({"y": [STORM]})).mark_rule(color=RED, strokeDash=[6, 4]).encode(y="y:Q")


def time_axis(field="time", fmt="%H:%M", title=None):
    return alt.X(f"{field}:T", title=title, scale=UTC, axis=alt.Axis(format=fmt, labelOverlap=True))


st.title("SolarSentinel")
st.caption("Geomagnetic storm forecast · Kp of the 3-hour block that starts about one hour from now · "
           "model: GRU seed ensemble, second opinion: LightGBM")

tab_live, tab_whatif, tab_replay, tab_data = st.tabs(["Live", "What if?", "Replay", "Data"])

# ---- Live: redraws itself every 60 s while the page is open ----------------------------------------
with tab_live:
    @st.fragment(run_every="60s")
    def live_view():
        try:
            sw, kp, f, g = live()
        except requests.RequestException as e:
            st.error(f"NOAA is not reachable: {e}. Replay still works.")
            return
        now = pd.Timestamp.now(tz="UTC")
        buf = pd.read_parquet(model.BUFFER)
        st.info(f"This page saves new NOAA minutes every 60 s, **but only while it is open in a browser**. "
                f"A closed page leaves a gap. Newest saved minute: {buf.index.max():%d %b %H:%M} UTC · "
                f"longest gap in the last 24 h: {model.longest_gap(buf)} min. "
                f"To record without a browser: `uv run python _visuals/dashboard/model.py --record`",
                title="Live recording", icon=":material/fiber_manual_record:")

        block = f"{f['target']:%H:%M}–{f['target'] + pd.Timedelta(hours=3):%H:%M} UTC"
        if f["warning"]:
            st.error(f"Kp up to {f['high']:.1f} ({g_class(f['high'])}) possible.", title=f"Storm warning for {block}")
        else:
            st.success(f"Forecast Kp {f['kp']:.1f}, 80% interval {f['low']:.1f}–{f['high']:.1f}.",
                       title=f"No storm expected for {block}")
        age = (now - f["l1_last"]).total_seconds() / 60
        if age > 15:
            st.warning(f"The newest measurement is {age:.0f} min old.", title="Stale data")
        if not f["eligible"]:
            st.warning(f"Only {f['joint_minutes']} of 180 minutes measured (rule: 144, one in the last 5). "
                       "The forecast is less reliable.", title="Little data")

        c = st.columns(4)
        c[0].metric("Forecast Kp (GRU)", f"{f['kp']:.1f} · {g_class(f['kp'])}",
                    f"{f['kp'] - f['last_kp']:+.1f} vs last block", delta_color="inverse")
        c[1].metric("80% interval", f"{f['low']:.1f}–{f['high']:.1f}")
        c[2].metric("Storm probability", f"{100 * f['p']:.0f}%")
        c[3].metric("LightGBM (second opinion)", f"{g['kp']:.1f} · {g_class(g['kp'])}",
                    f"{100 * g['p']:.0f}% storm probability", delta_color="off")
        lead = (f["target"] - now).total_seconds() / 60
        st.caption(f"Input window ends {f['issue']:%d %b %H:%M} UTC (time at Earth). "
                   + (f"The block starts in {lead:.0f} min." if lead > 0 else
                      f"The block has started; the next forecast comes when the window reaches "
                      f"{f['issue'] + pd.Timedelta(hours=3):%H:%M} UTC.")
                   + " Warning when the upper 90% quantile ≥ 5.15. Last Kp: "
                   + f"{f['last_kp']:.1f} (NOAA estimate).")

        hist = kp[kp.index >= f["target"] - pd.Timedelta(days=2)].rename("Kp").rename_axis("time").reset_index()
        hist["kind"] = "measured"
        fc = pd.DataFrame({"time": [f["target"]], "Kp": [f["kp"]], "low": [f["low"]], "high": [f["high"]],
                           "kind": ["forecast"]})
        bars = alt.Chart(pd.concat([hist, fc])).mark_bar(size=12).encode(
            x=time_axis(fmt="%d %b %H:%M"), y=alt.Y("Kp:Q", scale=alt.Scale(domain=[0, 9])),
            color=alt.Color("kind:N", title=None, scale=alt.Scale(domain=["measured", "forecast"], range=["#7d8799", BLUE])))
        interval = alt.Chart(fc).mark_rule(color=BLUE, strokeWidth=2).encode(x="time:T", y="low:Q", y2="high:Q")
        with st.container(border=True):
            st.markdown("**Kp of the last two days and our forecast**")
            st.altair_chart((bars + interval + storm_line()).properties(height=260),
                            alt=f"Kp of the last two days; forecast {f['kp']:.1f} for {block}")

        w = f["earth"][f["earth"].index > f["earth"].index.max() - pd.Timedelta(hours=6)].rename_axis("time").reset_index()
        issue = alt.Chart(pd.DataFrame({"time": [f["issue"]]})).mark_rule(color=RED, strokeDash=[4, 3]).encode(x="time:T")
        left, right = st.columns(2)
        for col, field, label, color in [(left, "bz_gsm", "Bz (nT) · negative = south, drives storms", TEAL),
                                         (right, "speed", "Solar wind speed (km/s)", ORANGE)]:
            with col.container(border=True):
                st.markdown(f"**{label}**")
                line = alt.Chart(w).mark_line(color=color).encode(
                    x=time_axis(title="UTC, time of arrival at Earth"),
                    y=alt.Y(f"{field}:Q", title=None, scale=alt.Scale(zero=False)))
                st.altair_chart((line + issue).properties(height=200), alt=f"{label}, last 6 hours")
        st.caption("Red dashed line: end of the forecast window. L1 data are shifted by distance ÷ speed, "
                   f"about {model.L1_TO_BOW_SHOCK_KM / sw['speed'].dropna().iloc[-1] / 60:.0f} min right now.")

    live_view()

# ---- What if? ----------------------------------------------------------------------------------------
SLIDERS = {"bz_gsm": ("Bz (nT)", -50.0, 20.0, 0.5), "by_gsm": ("By (nT)", -30.0, 30.0, 0.5),
           "density": ("Density (p/cm³)", 0.0, 60.0, 0.5), "speed": ("Speed (km/s)", 250.0, 1200.0, 10.0)}
PRESETS = {"Quiet day": {"bz_gsm": 3.0, "by_gsm": 2.0, "density": 4.0, "speed": 380.0},
           "May 2024 storm": {"bz_gsm": -35.0, "by_gsm": 20.0, "density": 35.0, "speed": 700.0},
           "Halloween 2003": {"bz_gsm": -25.0, "by_gsm": 15.0, "density": 15.0, "speed": 1100.0}}

with tab_whatif:
    st.markdown("Move the solar wind and see what the GRU would forecast. "
                "A value counts as if it had held for the whole 3-hour window. Last Kp stays as live.")
    try:
        f = live()[2]
    except requests.RequestException:
        f = None
        st.error("NOAA is not reachable, so there is no live window to start from.")
    if f is not None:
        for k, v in PRESETS["Quiet day"].items():
            st.session_state.setdefault(k, v)
        ctrl, result = st.columns([1, 2])
        with ctrl.container(border=True):
            for name, values in PRESETS.items():
                if st.button(name, width="stretch"):
                    st.session_state.update(values)
            x = {k: st.slider(label, lo, hi, key=k, step=step) for k, (label, lo, hi, step) in SLIDERS.items()}

        def windows(values):
            """The live window with the chosen values held constant; |B| raised if Bz and By need it."""
            w = f["window"].copy()
            for col, v in values.items():
                w[col] = v
            w["b_mag"] = np.fmax(w["b_mag"], np.hypot(w["by_gsm"], w["bz_gsm"]))
            return w.to_numpy()

        bzs = np.arange(-50, 21, 5.0)
        runs = [x] + [{**x, "bz_gsm": v} for v in bzs]                  # first: your values, then a Bz sweep
        r = model.predict(ens, np.stack([windows(v) for v in runs]), [f["last_kp"]] * len(runs), [f["target"]] * len(runs))
        with result.container(border=True):
            a, b = st.columns(2)
            a.metric("Forecast Kp", f"{r['kp'][0]:.1f} · {g_class(r['kp'][0])}")
            b.metric("Storm probability", f"{100 * r['p'][0]:.0f}%")
            curve = pd.DataFrame({"Bz": bzs, "Kp": r["kp"][1:]})
            dot = alt.Chart(pd.DataFrame({"Bz": [x["bz_gsm"]], "Kp": [r["kp"][0]]})).mark_point(
                color=RED, size=120, filled=True).encode(x="Bz:Q", y="Kp:Q")
            st.altair_chart((alt.Chart(curve).mark_line(color=BLUE).encode(
                x=alt.X("Bz:Q", title="Bz (nT), other values as set"), y=alt.Y("Kp:Q", scale=alt.Scale(domain=[0, 9])))
                + storm_line() + dot).properties(height=260), alt="Forecast Kp against Bz for the chosen solar wind")
        st.caption("A what-if, not a forecast: far-out values were rare in training, so answers there are less reliable.")

# ---- Replay ------------------------------------------------------------------------------------------
with tab_replay:
    st.markdown("What both models would have forecast one hour before each block, from the archive (2021 – Oct 2026).")
    try:
        raw, rows = archive()
    except FileNotFoundError:
        raw = None
        st.info("The archive files are missing: download release data-v1 into Nooshin/results/notebook_03/.")
    if raw is not None:
        c1, c2 = st.columns([1, 2], vertical_alignment="bottom")
        day = c1.date_input("First day", pd.Timestamp("2024-05-08"), min_value=pd.Timestamp("2021-01-01"),
                            max_value=pd.Timestamp("2026-10-22"))
        days = c2.slider("Days", 2, 10, 6)
        start = pd.Timestamp(day, tz="UTC")
        sel = ((rows["target_block_utc"] >= start) & (rows["target_block_utc"] < start + pd.Timedelta(days=days))).to_numpy()
        if not sel.any():
            st.info("No archive forecasts in this period.")
        else:
            args = (raw[sel], rows["last_kp"].to_numpy()[sel], rows["target_block_utc"][sel])
            r, rg = model.predict(ens, *args), model.predict_lgbm(lgbm, *args)
            d = pd.DataFrame({"block": rows["target_block_utc"][sel].to_numpy(), "observed": rows["target_kp"].to_numpy()[sel],
                              "GRU": r["kp"], "LightGBM": rg["kp"], "low": r["low"], "high": r["high"]})
            x = time_axis("block", "%d %b %H:%M", "Block start (UTC)")
            band = alt.Chart(d).mark_area(opacity=0.25, color=BLUE, interpolate="step-after").encode(x=x, y="low:Q", y2="high:Q")
            lines = alt.Chart(d.melt(["block", "low", "high"], ["observed", "GRU", "LightGBM"], "series", "Kp")).mark_line(
                interpolate="step-after").encode(
                x=x, y=alt.Y("Kp:Q", scale=alt.Scale(domain=[0, 9.5])),
                color=alt.Color("series:N", title=None, scale=alt.Scale(domain=["observed", "GRU", "LightGBM"],
                                                                         range=[ORANGE, BLUE, TEAL])))
            with st.container(border=True):
                st.altair_chart((band + lines + storm_line()).properties(height=360),
                                alt="Observed Kp against the GRU and LightGBM forecasts")
                st.caption("Blue band: GRU 80% interval. Red dashed: storm level.")
            storm = d["observed"] >= STORM
            c = st.columns(3)
            c[0].metric("Storm blocks", int(storm.sum()))
            c[1].metric("Warned · GRU / LightGBM", f"{int((r['warning'] & storm).sum())} / {int((rg['warning'] & storm).sum())}")
            c[2].metric("False warnings · GRU / LightGBM",
                        f"{int((r['warning'] & ~storm).sum())} / {int((rg['warning'] & ~storm).sum())}")

# ---- Data --------------------------------------------------------------------------------------------
with tab_data:
    st.markdown("**Recorded live minutes** (ring buffer, file `_visuals/dashboard/live_buffer.parquet`, "
                "kept 30 days). Each minute keeps its spacecraft and when we first received it.")
    if model.BUFFER.exists():
        buf = pd.read_parquet(model.BUFFER)
        st.dataframe(buf.tail(30).iloc[::-1].round(2), alt="Newest recorded NOAA minutes")
        st.download_button("Download as CSV", buf.to_csv().encode(), "live_buffer.csv", "text/csv")
    with st.expander("How it works"):
        st.markdown("""
- **Data:** NOAA real-time solar wind from the spacecraft at L1, 1.5 million km in front of Earth.
  Each minute is shifted to its arrival at Earth (distance ÷ speed), like the OMNI archive the models learned from.
- **GRU seed ensemble** (Nooshin, notebooks 05b/07): three small neural networks read the last 180 minutes;
  their mean is the forecast. Test 2021–2025: RMSE 0.771 (persistence 1.133).
- **LightGBM** (notebook 04): 68 physical features of the same window. Test RMSE 0.787.
- **Limits:** the strongest storms come out about one Kp unit too low, and the first block of a sudden storm is
  often missed: its solar wind has not reached L1 yet.
""")
