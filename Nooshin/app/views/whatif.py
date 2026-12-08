"""What-if lab: change the solar wind and watch the forecast respond."""
import numpy as np
import pandas as pd
import streamlit as st

from core import assets, explain, forecast, scenario, theme, ui

ui.page_header("What-if lab",
               "The same models as the live forecast, fed with solar wind you design. Every change runs the GRU seed "
               "ensemble, LightGBM and the multi-task GRU again; all figures follow the sliders.")

models = assets.models()
ensemble, rules = models["kp"], models["rules"]
reference = assets.scenario_reference()
BZ_GRID, SPEED_GRID = np.arange(-50.0, 20.01, 2.5), np.arange(300.0, 1000.01, 25.0)


def headline(out, label):
    kp, lo, hi = out["gru_kp"][0], out["gru_interval_lo"][0], out["gru_interval_hi"][0]
    g, words = theme.g_class(kp)
    st.html(f"""<div class="ss-hero" style="background:linear-gradient(135deg,#1d3461,#2f5597);
            border-left:10px solid {theme.kp_colour(kp)};"><div class="sub">{label} · GRU seed ensemble</div>
            <h2>Kp {kp:.2f} <span style="font-size:1.05rem;opacity:.85">≈ {theme.kp_label(kp)} · {g + ' ' if g else ''}{words}</span></h2>
            <div class="sub">80% interval {lo:.2f}–{hi:.2f} · storm probability {out['gru_storm_probability'][0]:.1%} ·
            {'⚠️ storm warning' if out['gru_warning'][0] else 'no warning'}</div></div>""")
    st.html(theme.mini_kpis([(f"{out['lgbm_kp'][0]:.2f}", "LightGBM Kp", "second opinion"),
                             (f"{out['hp30_max'][0]:.1f}", "Hp30 max", "half-hourly index"),
                             (f"{out['sym_h_min'][0]:.0f} nT", "SYM-H min", "ring current"),
                             (f"{out['ae_max'][0]:.0f} nT", "AE max", "auroral electrojets")]))


def experience_notes(raw, last_kp):
    notes = scenario.outside_experience(scenario.window_summary(raw), reference, last_kp)
    for level, text in notes:
        (st.error if level == 2 else st.warning)(text + ". The forecast extrapolates and is less reliable.")


@st.cache_data(show_spinner="Computing the sensitivity surface (841 forecasts)...", max_entries=32)
def surface_for(settings, target_block):
    s = scenario.Scenario(**settings)
    return scenario.sensitivity_grid(ensemble, s, target_block, BZ_GRID, SPEED_GRID)


@st.cache_data(show_spinner="Explaining the forecast...", max_entries=64)
def shares_for(raw, filled, last_kp, target_block):
    return explain.attribution(ensemble, raw, filled, last_kp, target_block)


def figures(base_raw, base_filled, base_kp, raw, filled, last_kp, target, labels, key, settings=None):
    """The dynamic figures of one comparison, in the order of the page."""
    f_base = scenario.forecast(ensemble, rules, base_raw, base_kp, target, base_filled)
    f_scen = scenario.forecast(ensemble, rules, raw, last_kp, target, filled)
    ui.section("Baseline against your scenario", "Both are forecast for the same target block with the same models.")
    ui.show(scenario.compare_figure(f_base, f_scen, labels), key=f"{key}_compare")
    ui.show(scenario.member_fan(f_base, f_scen, labels), key=f"{key}_fan")
    for quantity in ("bz_gsm", "speed", "density"):
        ui.show(scenario.input_overlay(base_raw, raw, quantity, labels), key=f"{key}_input_{quantity}")
    ui.section("Why this forecast?", "Exact Shapley values of the seven input groups (128 combinations).")
    shares = shares_for(raw[0], filled[0], last_kp, target)
    st.markdown("**In words:** " + "; ".join(explain.summary(shares)) + ".")
    ui.show(explain.waterfall(shares), key=f"{key}_waterfall")
    if settings is not None:
        ui.section("Sensitivity surface", "The forecast for every Bz and speed of the new regime, all other settings "
                                          "kept; the marker is your scenario.")
        grid = surface_for(settings, target)
        ui.show(scenario.surface_3d(BZ_GRID, SPEED_GRID, grid, (settings["speed_after"], settings["bz_after"],
                                                               f_scen["kp"])), key=f"{key}_surface")
    return f_base, f_scen


tab_build, tab_real = st.tabs(["Design a scenario", "Change a real storm"])

# -- Design a scenario --------------------------------------------------------------------------------------
with tab_build:
    preset_name = st.segmented_control("Start from", list(scenario.PRESETS), default="CME arrival, southward field",
                                       key="preset") or "CME arrival, southward field"
    base_name = st.selectbox("Baseline to compare with", list(scenario.PRESETS), index=0, key="baseline")
    preset = scenario.PRESETS[preset_name]
    st.caption("A steady background, then a new regime in the last minutes of the 3-hour window, as when a coronal "
               "mass ejection (CME) arrives. The forecast is for the 3-hour block that starts 60 minutes after the "
               "window ends.")
    controls, output = st.columns([1, 1.35], gap="large")
    with controls:
        with st.container(border=True):
            st.markdown("**New regime** (end of the window)")
            minutes_after = st.slider("Duration (minutes)", 0, 180, int(preset.minutes_after), 10, key=f"m_{preset_name}")
            bz_after = st.slider("Bz (nT, GSM; negative = southward)", -60.0, 30.0, float(preset.bz_after), 1.0,
                                 key=f"bz_{preset_name}")
            speed_after = st.slider("Speed (km/s)", 250, 1100, int(preset.speed_after), 10, key=f"v_{preset_name}")
            density_after = st.slider("Density (cm⁻³)", 0.5, 60.0, float(preset.density_after), 0.5,
                                      key=f"n_{preset_name}")
        with st.container(border=True):
            st.markdown("**Background and context**")
            bz_before = st.slider("Background Bz (nT)", -20.0, 20.0, float(preset.bz_before), 1.0, key=f"bzb_{preset_name}")
            speed_before = st.slider("Background speed (km/s)", 250, 900, int(preset.speed_before), 10,
                                     key=f"vb_{preset_name}")
            density_before = st.slider("Background density (cm⁻³)", 0.5, 40.0, float(preset.density_before), 0.5,
                                       key=f"nb_{preset_name}")
            by = st.slider("By (nT, GSM)", -30.0, 30.0, float(preset.by), 1.0, key=f"by_{preset_name}")
            kp_options = [round(k / 3, 3) for k in range(28)]
            last_kp = st.select_slider("Kp of the last completed block", kp_options,
                                       value=min(kp_options, key=lambda k: abs(k - preset.last_kp)),
                                       format_func=theme.kp_label, key=f"kp_{preset_name}")
            next_block = (pd.Timestamp.now(tz="UTC") + pd.Timedelta(minutes=60)).floor("3h") + pd.Timedelta(hours=3)
            target_date = st.date_input("Date of the target block", next_block.date(), key="date")
            target_hour = st.select_slider("Start of the target block (UTC)", [0, 3, 6, 9, 12, 15, 18, 21],
                                           next_block.hour, format_func=lambda h: f"{h:02d}:00", key="hour")
    s = scenario.Scenario(bz_before=bz_before, bz_after=bz_after, minutes_after=minutes_after,
                          speed_before=speed_before, speed_after=speed_after, density_before=density_before,
                          density_after=density_after, by=by, last_kp=last_kp)
    target = pd.Timestamp(target_date).tz_localize("UTC") + pd.Timedelta(hours=target_hour)
    raw = scenario.build_window(s)
    filled = scenario.filled_for(raw)
    out = forecast.run(models, raw, filled, [last_kp], [target])
    with output:
        headline(out, "Your scenario")
        experience_notes(raw, last_kp)
    base_s = scenario.PRESETS[base_name]
    base_raw = scenario.build_window(base_s)
    settings = {k: v for k, v in s.as_dict().items()}
    f_base, f_scen = figures(base_raw, scenario.filled_for(base_raw), base_s.last_kp, raw, filled, last_kp, target,
                             (f"baseline: {base_name.lower()}", "your scenario"), "build", settings)
    ui.download_table(pd.DataFrame(raw[0], columns=["bz_gsm", "speed", "density", "by_gsm", "b_mag"],
                                   index=pd.Index(np.arange(-179, 1), name="minute before issue")),
                      "Scenario input window (CSV)", "solarsentinel_scenario_window.csv", "dl_scenario_window")
    ui.download_json({"scenario": s.as_dict(), "target_block_utc": target, "baseline": base_name,
                      "forecast": {k: v for k, v in f_scen.items() if k != "members"},
                      "members": f_scen["members"], "baseline_forecast": {k: v for k, v in f_base.items()
                                                                          if k != "members"}},
                     "Scenario and its forecast (JSON)", "solarsentinel_scenario.json", "dl_scenario_json")

# -- Change a real storm ------------------------------------------------------------------------------------
with tab_real:
    windows = assets.scenario_windows()
    issue = pd.to_datetime(windows["issue_utc"], utc=True)
    names = list(windows["case_names"])
    replay = assets.replay_forecasts().set_index("issue_utc")
    storm = st.selectbox("Storm", names, key="real_storm")
    in_storm = np.flatnonzero(windows["case_names"][windows["case"]] == storm)
    labels_ = [f"{issue[i]:%d %b %Y %H:%M} UTC (observed Kp {windows['observed_kp'][i]:.2f})" for i in in_storm]
    peak = int(in_storm[np.argmax(windows["observed_kp"][in_storm])])
    choice = st.selectbox("Issue time of the forecast", labels_, index=int(np.flatnonzero(in_storm == peak)[0]),
                          key="real_issue")
    i = int(in_storm[labels_.index(choice)])
    row = replay.loc[issue[i]]
    st.caption("Change the real solar wind of this window and see what the model would have forecast.")
    c1, c2, c3 = st.columns(3)
    bz_factor = c1.slider("Bz multiplied by (negative flips north and south)", -2.0, 2.0, 1.0, 0.1, key="real_bz")
    speed_offset = c2.slider("Speed changed by (km/s)", -300, 300, 0, 10, key="real_speed")
    density_factor = c3.slider("Density multiplied by", 0.2, 3.0, 1.0, 0.1, key="real_density")
    raw_real, filled_real = windows["raw"][i:i + 1].astype(np.float64), windows["filled"][i:i + 1].astype(np.float64)
    raw_changed, filled_changed = scenario.modify_window(raw_real, filled_real, bz_factor, speed_offset, density_factor)
    out_real = forecast.run(models, raw_changed, filled_changed, [row["last_kp"]], [row["target_block_utc"]])
    left, right = st.columns(2)
    with left:
        st.metric("observed Kp of the block", f"{row['observed_kp']:.2f}")
        st.metric("forecast made at the time", f"{row['gru_kp']:.2f}")
    with right:
        headline(out_real, "Changed window")
        experience_notes(raw_changed, row["last_kp"])
    figures(raw_real, filled_real, row["last_kp"], raw_changed, filled_changed, row["last_kp"], row["target_block_utc"],
            ("real window", "changed window"), "real")
