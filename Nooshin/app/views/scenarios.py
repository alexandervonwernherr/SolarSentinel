"""What-if lab: change the solar wind and watch the forecast respond."""
import numpy as np
import pandas as pd
import streamlit as st

from core import assets, charts, forecast, model, scenario, theme

st.title("What-if lab")
st.caption("The same models as the live forecast, fed with solar wind you design. Each change runs the GRU "
           "ensemble, LightGBM and the multi-task GRU again.")

models = assets.models()
reference = assets.scenario_reference()


def result_panel(out, i=0, label="Forecast"):
    kp, lo, hi = out["gru_kp"][i], out["gru_interval_lo"][i], out["gru_interval_hi"][i]
    g, words = theme.g_class(kp)
    st.html(f"""<div class="ss-hero" style="background:linear-gradient(135deg,#1f2430,#33405a);
            border-left:10px solid {theme.kp_colour(kp)};"><div class="sub">{label} · GRU seed ensemble</div>
            <h2>Kp {kp:.2f} <span style="font-size:1.05rem;opacity:.85">≈ {theme.kp_label(kp)} · {g + ' ' if g else ''}{words}</span></h2>
            <div class="sub">80% interval {lo:.2f}–{hi:.2f} · storm probability {out['gru_storm_probability'][i]:.1%} ·
            {'⚠️ storm warning' if out['gru_warning'][i] else 'no warning'}</div></div>""")
    st.html(theme.mini_kpis([(f"{out['lgbm_kp'][i]:.2f}", "LightGBM Kp", "second opinion"),
                             (f"{out['hp30_max'][i]:.1f}", "Hp30 max", "half-hourly index"),
                             (f"{out['sym_h_min'][i]:.0f} nT", "SYM-H min", "ring current"),
                             (f"{out['ae_max'][i]:.0f} nT", "AE max", "auroral electrojets")]))


def experience_notes(raw, last_kp):
    notes = scenario.outside_experience(scenario.window_summary(raw), reference, last_kp)
    for level, text in notes:
        (st.error if level == 2 else st.warning)(text + ". The forecast extrapolates and is less reliable.")


tab_build, tab_real = st.tabs(["Design a scenario", "Change a real storm"])

# ---------------------------------------------------------------------------------------------
with tab_build:
    preset_name = st.segmented_control("Start from", list(scenario.PRESETS), default="CME arrival, southward field",
                                       key="preset")
    base = scenario.PRESETS[preset_name or "CME arrival, southward field"]
    st.caption("A steady background, then a new regime in the last minutes of the 3-hour window, as when a coronal "
               "mass ejection (CME) arrives. The forecast is for the 3-hour block that starts 60 minutes after the "
               "window ends.")
    controls, output = st.columns([1, 1.35], gap="large")
    with controls:
        with st.container(border=True):
            st.markdown("**New regime** (end of the window)")
            minutes_after = st.slider("Duration (minutes)", 0, 180, int(base.minutes_after), 10,
                                      key=f"m_{preset_name}")
            bz_after = st.slider("Bz (nT, GSM; negative = southward)", -60.0, 30.0, float(base.bz_after), 1.0,
                                 key=f"bz_{preset_name}")
            speed_after = st.slider("Speed (km/s)", 250, 1100, int(base.speed_after), 10, key=f"v_{preset_name}")
            density_after = st.slider("Density (cm⁻³)", 0.5, 60.0, float(base.density_after), 0.5,
                                      key=f"n_{preset_name}")
        with st.container(border=True):
            st.markdown("**Background and context**")
            bz_before = st.slider("Background Bz (nT)", -20.0, 20.0, float(base.bz_before), 1.0,
                                  key=f"bzb_{preset_name}")
            speed_before = st.slider("Background speed (km/s)", 250, 900, int(base.speed_before), 10,
                                     key=f"vb_{preset_name}")
            density_before = st.slider("Background density (cm⁻³)", 0.5, 40.0, float(base.density_before), 0.5,
                                       key=f"nb_{preset_name}")
            by = st.slider("By (nT, GSM)", -30.0, 30.0, float(base.by), 1.0, key=f"by_{preset_name}")
            kp_options = [round(k / 3, 3) for k in range(28)]
            last_kp = st.select_slider("Kp of the last completed block", kp_options,
                                       value=min(kp_options, key=lambda k: abs(k - base.last_kp)),
                                       format_func=theme.kp_label, key=f"kp_{preset_name}")
            target_date = st.date_input("Date of the target block", pd.Timestamp("2026-12-07").date(),
                                        key="date")
            target_hour = st.select_slider("Start of the target block (UTC)", [0, 3, 6, 9, 12, 15, 18, 21], 12,
                                           format_func=lambda h: f"{h:02d}:00", key="hour")
    s = scenario.Scenario(bz_before=bz_before, bz_after=bz_after, minutes_after=minutes_after,
                          speed_before=speed_before, speed_after=speed_after, density_before=density_before,
                          density_after=density_after, by=by, last_kp=last_kp)
    target = pd.Timestamp(target_date).tz_localize("UTC") + pd.Timedelta(hours=target_hour)
    raw = scenario.build_window(s)
    out = forecast.run(models, raw, model.fill_gaps_carry(raw), [last_kp], [target])
    with output:
        result_panel(out)
        experience_notes(raw, last_kp)
        frame = charts.window_frame(raw, target - pd.Timedelta(minutes=60))
        figs = charts.solar_wind_figures(frame, time_label="scenario window, UTC", height=210)
        c1, c2 = st.columns(2)
        c1.plotly_chart(figs["field"], width="stretch")
        c2.plotly_chart(figs["speed"], width="stretch")
        c3, c4 = st.columns(2)
        c3.plotly_chart(figs["density"], width="stretch")
        c4.plotly_chart(figs["newell"], width="stretch")

    st.subheader("Where is the storm threshold?")
    st.caption("Forecast Kp of the GRU ensemble for every combination of speed and Bz of the new regime, all other "
               "settings as above. The dashed line marks the storm level Kp 5−; the cross is your scenario.")

    @st.cache_data(show_spinner="Computing 400 forecasts...", max_entries=32)
    def sensitivity(params, target_iso):
        bz_grid = np.linspace(-40, 20, 20)
        v_grid = np.linspace(300, 1000, 20)
        raws = []
        for bz in bz_grid:
            for v in v_grid:
                raws.append(scenario.build_window(scenario.Scenario(**{**params, "bz_after": bz, "speed_after": v,
                                                                       "minutes_after": max(params["minutes_after"], 10)}))[0])
        raws = np.stack(raws)
        n = len(raws)
        kp = forecast.run_kp_only(assets.models(), raws, model.fill_gaps_carry(raws), [params["last_kp"]] * n,
                                  [pd.Timestamp(target_iso)] * n)["kp"].reshape(len(bz_grid), len(v_grid))
        return bz_grid, v_grid, kp

    bz_grid, v_grid, kp_grid = sensitivity(s.as_dict(), target.isoformat())
    st.plotly_chart(charts.sensitivity_map(bz_grid, v_grid, kp_grid, current=(speed_after, bz_after)),
                    width="stretch")
    if minutes_after == 0:
        st.caption("With a duration of 0 minutes the map uses a 10-minute new regime, so that its axes have an effect.")

# ---------------------------------------------------------------------------------------------
with tab_real:
    windows = assets.scenario_windows()
    names = [str(n) for n in windows["case_names"]]
    case = st.segmented_control("Storm", names, default=names[0], key="real_case") or names[0]
    idx = np.flatnonzero(windows["case"] == names.index(case))
    issues = [pd.Timestamp(str(t).replace("Z", ""), tz="UTC") for t in windows["issue_utc"][idx]]
    labels = [f"{t + pd.Timedelta(minutes=60):%d %b %H:%M}" for t in issues]
    default = int(np.argmax(windows["observed_kp"][idx]))
    pick = st.select_slider("Target block (UTC)", options=list(range(len(idx))), value=default,
                            format_func=lambda k: labels[k], key=f"real_block_{case}")
    i = idx[pick]
    c1, c2, c3 = st.columns(3)
    bz_factor = c1.slider("Scale Bz (−1 flips its direction)", -1.5, 2.0, 1.0, 0.1, key="bzf")
    speed_offset = c2.slider("Add to the speed (km/s)", -400, 400, 0, 25, key="voff")
    density_factor = c3.slider("Scale the density", 0.2, 3.0, 1.0, 0.1, key="nf")
    raw_real = windows["raw"][i:i + 1].astype(np.float64)
    target_real = issues[pick] + pd.Timedelta(minutes=60)
    last_kp_real = float(windows["static"][i, 0])
    raw_changed = scenario.modify_window(raw_real, bz_factor, speed_offset, density_factor)
    both = forecast.run(models, np.concatenate([raw_real, raw_changed]),
                        np.concatenate([model.fill_gaps_carry(raw_real), model.fill_gaps_carry(raw_changed)]),
                        [last_kp_real, last_kp_real], [target_real, target_real])
    left, right = st.columns(2, gap="large")
    with left:
        result_panel(both, 0, "As it happened")
        st.caption(f"Observed Kp of this block: **{windows['observed_kp'][i]:.2f}** "
                   f"({theme.kp_label(windows['observed_kp'][i])}). Both forecasts fill short gaps the way the live "
                   "forecast does, so any difference comes from your changes alone.")
    with right:
        result_panel(both, 1, "With your changes")
        experience_notes(raw_changed, last_kp_real)
    end_minute = issues[pick]
    original = charts.solar_wind_figures(charts.window_frame(raw_real, end_minute), height=200)
    changed = charts.solar_wind_figures(charts.window_frame(raw_changed, end_minute), height=200)
    c1, c2 = st.columns(2)
    c1.plotly_chart(original["field"].update_layout(title="Magnetic field, as it happened"), width="stretch")
    c2.plotly_chart(changed["field"].update_layout(title="Magnetic field, with your changes"), width="stretch")
