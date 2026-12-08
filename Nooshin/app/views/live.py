"""Live forecast: the solar wind measured now at L1, shifted to Earth, and the forecast for the next 3-hour block."""
import numpy as np
import pandas as pd
import requests
import streamlit as st

from core import assets, aurora, charts, explain, forecast, live, swpc, theme, trackrecord, ui

SDO = "https://sdo.gsfc.nasa.gov/assets/img/latest"   # latest images of NASA's Solar Dynamics Observatory
rules_scores = assets.read_json("model/ensemble_rules.json")["notebook_07_scores"]["test_2021_2025"]
scores_ci = assets.finding("scores_test_2021_2025_ci95")
rmse_test = scores_ci[scores_ci["metric"] == "RMSE of Kp, all forecasts"].set_index("forecast")["value"]

ui.page_header("Live geomagnetic storm forecast",
               "Kp of the next 3-hour block from the solar wind measured right now at the L1 point, 1.5 million km "
               "towards the Sun. Updated every 5 minutes from the NOAA SWPC real-time solar wind and the GFZ Kp nowcast.")


@st.cache_data(ttl=300, show_spinner="Fetching the real-time solar wind and the Kp nowcast...")
def live_state(bucket):
    """Everything the page shows for one 5-minute bucket (the argument only renews the cache)."""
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
def swpc_state(bucket):
    return swpc.fetch_three_day(requests.Session())


@st.cache_data(show_spinner="Explaining the forecast...")
def explanation(raw, filled, last_kp, target_block):
    ensemble = assets.models()["kp"]
    return (explain.attribution(ensemble, raw, filled, last_kp, target_block),
            explain.occlusion_in_time(ensemble, raw, filled, last_kp, target_block))


@st.fragment(run_every="5min")
def page():
    try:
        state = live_state(pd.Timestamp.now(tz="UTC").floor("5min"))
    except live.LiveDataError as error:
        st.error(f"Real-time data are not available right now: {error}")
        st.info("The storm replay, the what-if lab and the evaluation pages work without live data.")
        return

    windows, results, kp_nowcast, now = state["windows"], state["results"], state["kp_nowcast"], state["fetched_at"]
    if not windows:
        st.warning("The real-time solar wind does not yet cover a full 180-minute window.")
        return
    latest = windows[-1]
    shown = latest if latest["can_forecast"] else next((w for w in reversed(windows) if w["can_forecast"]), None)
    if not latest["can_forecast"]:
        st.warning(f"No forecast for the block starting {latest['target_block_utc']:%d %b %H:%M} UTC: "
                   + "; ".join(latest["reasons"]) + ".")
    if shown is None:
        st.info("None of the blocks of the last 24 hours had enough real-time data for a forecast.")
        return
    if shown is not latest:
        st.info(f"Shown below: the latest block with a forecast, {shown['target_block_utc']:%d %b %H:%M} UTC.")

    r = results[shown["target_block_utc"]]
    start, end = shown["target_block_utc"], shown["target_block_utc"] + pd.Timedelta(hours=3)
    kp, lo, hi = float(r["gru_kp"]), float(r["gru_interval_lo"]), float(r["gru_interval_hi"])
    quantiles = (float(r["gru_q10"]), float(r["gru_q50"]), float(r["gru_q90"]))
    g, words = theme.g_class(kp)

    # -- Headline --------------------------------------------------------------------------------------------
    left, middle, right = st.columns([1.15, 1.0, 1.0], gap="medium")
    with left:
        st.plotly_chart(charts.kp_gauge(kp, lo, hi, title=f"Kp {start:%d %b %H:%M}–{end:%H:%M} UTC"),
                        width="stretch", config=ui.PLOT_CONFIG)
        st.html(theme.impact_ladder(kp))
    with middle:
        badge = f"{g} · {words}" if g else words
        warn = "⚠️ STORM WARNING" if r["gru_warning"] else "no storm warning"
        st.html(f"""<div class="ss-hero" style="background:linear-gradient(135deg,#1d3461,#2f5597);
                border-left:10px solid {theme.kp_colour(kp)};">
                <div class="sub">Forecast Kp (GRU seed ensemble)</div>
                <h2>{kp:.2f} <span style="font-size:1.1rem;opacity:.85">≈ Kp {theme.kp_label(kp)}</span></h2>
                <div class="sub">{badge} · {warn}</div></div>""")
        st.metric("Probability of a storm (Kp ≥ 5−)", f"{r['gru_storm_probability']:.1%}",
                  help="Storm probability of the GRU seed ensemble for the target block.")
        st.metric("80% interval", f"{lo:.2f} – {hi:.2f}",
                  help=f"Conformalized 10–90% quantile band; it covered {rules_scores['interval coverage']:.1%} of "
                       "the test blocks 2021–2025.")
        st.html(f"""<div class="ss-sun">
                <figure><img src="{SDO}/latest_512_0171.jpg" alt="The Sun's corona, NASA SDO">
                <figcaption>The corona now (extreme ultraviolet, 171 Å)</figcaption></figure>
                <figure><img src="{SDO}/latest_512_HMIIC.jpg" alt="The Sun's surface with sunspots, NASA SDO">
                <figcaption>The surface now, with sunspots</figcaption></figure></div>""")
        st.caption("The Sun right now, as seen by NASA's Solar Dynamics Observatory (images: NASA/SDO and the AIA "
                   "and HMI science teams). Coronal holes and active regions here are where tomorrow's solar wind "
                   "and eruptions come from.")
    with right:
        with st.container(border=True):
            st.markdown("**Second opinion: LightGBM**")
            st.markdown(f"Kp **{r['lgbm_kp']:.2f}** (80%: {r['lgbm_interval_lo']:.2f}–{r['lgbm_interval_hi']:.2f}) · "
                        f"{'⚠️ warning' if r['lgbm_warning'] else 'no warning'}")
            st.caption(f"Tree model on 68 physical features; RMSE {rmse_test['LightGBM']:.3f} against "
                       f"{rmse_test['GRU, seed ensemble']:.3f} for the GRU ensemble (test 2021–2025).")
        with st.container(border=True):
            st.markdown("**Other indices of the same block** (multi-task GRU)")
            st.html(theme.mini_kpis([(f"{r['hp30_max']:.1f}", "Hp30 max", "half-hourly Kp-like index"),
                                     (f"{r['sym_h_min']:.0f} nT", "SYM-H min", "ring current; below −50 nT is a storm"),
                                     (f"{r['ae_max']:.0f} nT", "AE max", "auroral electrojets")]))
            st.caption("Descriptive skill only (not pre-registered); see Key findings.")

    position, delay = state["position"], state["delay"]
    st.caption(f"Solar wind measured by **{position['source']}** at {position['x_gse_km'] / 1e6:.2f} million km "
               f"({position['x_gse_km'] / live.EARTH_RADIUS_KM:.0f} Earth radii); it reaches Earth's bow shock "
               f"{delay.iloc[-1]:.0f} min later. The forecast uses the solar wind up to "
               f"{shown['issue_minute_utc']:%H:%M} UTC at the bow shock ({shown['joint_observed_minutes']} of 180 "
               f"minutes complete) and the GFZ nowcast Kp {shown['last_kp']:.2f} of the block "
               f"{shown['last_completed_block_utc']:%H:%M} UTC. Fetched {now:%d %b %Y %H:%M} UTC.")

    tabs = st.tabs(["Last 24 hours", "Why this forecast?", "Aurora and impacts", "NOAA SWPC 3-day forecast",
                    "Track record at this level", "Downloads"])

    # -- Last 24 hours ---------------------------------------------------------------------------------------
    rows = []
    for w in windows:
        res = results.get(w["target_block_utc"])
        rows.append({"target_block_utc": w["target_block_utc"], "observed_kp": kp_nowcast.get(w["target_block_utc"], np.nan),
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
    sw = state["bow_shock"].reset_index(names="time_utc")
    sw = sw[sw["time_utc"] >= sw["time_utc"].max() - pd.Timedelta(hours=24)]
    with tabs[0]:
        ui.show(charts.kp_timeline(blocks, "<b>Kp per 3-hour block</b>: GFZ nowcast (bars) and forecasts",
                                   selected=start, now=now))
        st.caption("Shaded below: the 180 minutes the forecast is based on. The dotted line is the current time; data "
                   "to its right have already been measured at L1 but have not yet reached Earth.")
        window_start = shown["issue_minute_utc"] - pd.Timedelta(minutes=179)
        figs = charts.solar_wind_figures(sw, shade=[(window_start, shown["issue_minute_utc"])], now=now)
        for key in ("field", "speed", "density", "newell"):
            ui.show(figs[key], key=f"live_sw_{key}")

    # -- Why this forecast? ----------------------------------------------------------------------------------
    with tabs[1]:
        shares, occlusion = explanation(shown["raw"][0], shown["filled"][0], shown["last_kp"], start)
        st.markdown("**In words:** " + "; ".join(explain.summary(shares)) + ".")
        output = st.radio("Explain", ["forecast Kp", "90% quantile (decides the storm warning)"], horizontal=True,
                          key="live_explain_output")
        if output == "forecast Kp":
            ui.show(explain.waterfall(shares), key="live_waterfall_kp")
        else:
            ui.show(explain.waterfall(shares, "q90", threshold=assets.models()["rules"].threshold),
                    key="live_waterfall_q90")
        ui.show(explain.time_heatmap(occlusion), key="live_heatmap")
        st.caption("Shapley values (Shapley 1953), computed exactly over all 128 combinations of the seven input groups; "
                   "a group that is switched off is set to its training mean, missing minutes stay missing.")

    # -- Aurora and impacts ----------------------------------------------------------------------------------
    with tabs[2]:
        view = st.radio("Map", list(aurora.VIEWS), horizontal=True, key="live_aurora_view")
        middle_of_block = start + pd.Timedelta(minutes=90)
        ui.show(aurora.aurora_map(kp, lo, hi, quantiles, middle_of_block, view), key="live_aurora_map")
        ui.show(aurora.city_outlook(kp, lo, hi, quantiles), key="live_city_outlook")
        st.html(theme.impact_ladder(kp))
        with st.expander("Every city: geomagnetic latitude, Kp needed, chance and darkness"):
            st.dataframe(aurora.city_table(kp, lo, hi, quantiles, middle_of_block).round(1), hide_index=True)

    # -- NOAA SWPC 3-day forecast ----------------------------------------------------------------------------
    with tabs[3]:
        try:
            issue = swpc_state(pd.Timestamp.now(tz="UTC").floor("30min"))
            ours = blocks.dropna(subset=["gru_kp"]).rename(columns={"target_block_utc": "block_utc", "gru_kp": "kp",
                                                                    "gru_interval_lo": "lo", "gru_interval_hi": "hi"})
            observed = kp_nowcast.dropna()
            ui.show(swpc.comparison_figure(issue, ours, observed, now=now), key="live_swpc")
            next_block = issue[issue["block_utc"] == start]
            if not next_block.empty:
                st.markdown(f"For the block {start:%d %b %H:%M} UTC, SWPC expects Kp **{next_block['kp'].iloc[0]:.2f}**"
                            f" (issued {issue['issued_utc'].iloc[0]:%d %b %H:%M} UTC); our forecast is **{kp:.2f}**.")
            st.caption("SWPC gives a forecast for three days, made by forecasters from observations of the Sun; ours "
                       "gives one block about 1 h ahead from the solar wind at L1. On the test blocks 2021–2025 ours "
                       "had about half the RMSE of SWPC at every SWPC lead time (see Key findings).")
        except live.LiveDataError as error:
            st.warning(f"The official NOAA SWPC 3-day forecast is not available right now: {error}")

    # -- Track record at this level --------------------------------------------------------------------------
    with tabs[4]:
        past = ui.past_forecasts()
        record = trackrecord.record(past, kp)
        a, b, c, d = st.columns(4)
        a.metric("past forecasts at this level", f"{record['cases']:,}",
                 help=f"Forecasts of Kp {record['range'][0]:.2f} to {record['range'][1]:.2f} in 2021–2026.")
        b.metric("observed afterwards (median)", f"{record['observed_median']:.2f}",
                 help=f"10–90% of the observed Kp: {record['observed_q10']:.2f} to {record['observed_q90']:.2f}.")
        c.metric("inside the 80% interval", f"{record['coverage']:.0%}")
        d.metric("a storm followed", f"{record['storm_share']:.0%}")
        ui.show(trackrecord.outcome_figure(record), key="live_outcomes")
        ui.show(trackrecord.level_figure(past, kp), key="live_levels")

    # -- Downloads -------------------------------------------------------------------------------------------
    with tabs[5]:
        current = {"target_block_utc": start, "issued_from_solar_wind_until_utc": shown["issue_minute_utc"],
                   "fetched_utc": now, "kp": kp, "interval_80_low": lo, "interval_80_high": hi,
                   "q10": quantiles[0], "q50": quantiles[1], "q90": quantiles[2],
                   "storm_probability": float(r["gru_storm_probability"]), "storm_warning": bool(r["gru_warning"]),
                   "lightgbm_kp": float(r["lgbm_kp"]), "last_completed_block_kp": shown["last_kp"],
                   "solar_wind_source": position["source"]}
        ui.download_json(current, "Current forecast (JSON)", f"solarsentinel_forecast_{start:%Y%m%d_%H%M}.json",
                         "dl_current")
        ui.download_table(blocks.sort_values("target_block_utc"), "Forecasts and Kp nowcast of the last 24 hours (CSV)",
                          f"solarsentinel_last24h_{start:%Y%m%d_%H%M}.csv", "dl_blocks")
        ui.download_table(sw, "Solar wind at the bow shock, last 24 hours, 1-minute values (CSV)",
                          f"solarsentinel_solar_wind_{start:%Y%m%d_%H%M}.csv", "dl_sw")
        st.caption("All times in UTC. Kp values as decimals (thirds: 3− = 2.67, 3o = 3.00, 3+ = 3.33).")

    with st.expander("How the live forecast is made, and its limits"):
        st.markdown("""
- **Data.** 1-minute magnetic field and plasma of the active spacecraft at L1 (NOAA SWPC real-time solar wind) and
  the GFZ Kp nowcast ([doi:10.5880/Kp.0001](https://doi.org/10.5880/Kp.0001)).
- **Propagation.** The model was trained on OMNI data, which are time-shifted to Earth's bow shock nose. The live
  data are shifted the same way: delay = (distance of the spacecraft − 13 Earth radii) / speed, with a 15-minute
  running median of the speed.
- **Inputs.** As in training: the 180 minutes ending 60 minutes before the target block, short gaps filled by the
  last observed value, and the Kp of the last completed block. Without at least 144 complete minutes, one of them in
  the last 5, no forecast is issued.
- **Limits.** Real-time data are not science-quality OMNI data; a storm that starts with a sudden southward turning
  can only be seen once that solar wind has reached L1, which gives about one hour of warning.
""")


page()
