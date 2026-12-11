"""What-if lab: when does solar wind become a storm?"""
import numpy as np
import pandas as pd
import streamlit as st

from core import assets, charts, scenario, theme
from kit import ui

SOURCES = ("Forecast: the same GRU seed ensemble as the live page, fed with solar wind you design. "
           "Reference ranges: training years 1995–2015.")
BZ_GRID, SPEED_GRID = np.arange(-50.0, 20.01, 5.0), np.arange(300.0, 1000.01, 50.0)
DEFAULT = "CME arrival, southward field"

models = assets.models()
ensemble, rules = models["kp"], models["rules"]


@st.cache_data(show_spinner="Computing the storm map (225 forecasts)...", max_entries=16)
def grid_for(settings, target_block):
    return scenario.sensitivity_grid(ensemble, scenario.Scenario(**settings), target_block, BZ_GRID, SPEED_GRID)


def verdict(f):
    g, words = theme.g_class(f["kp"])
    return ("Storm" if f["kp"] >= ui.STORM_KP - 1e-9 else "No storm"), f'{g + " " if g else ""}{words}'


ui.hero("Evidence", "When does solar wind become a storm?",
        "A storm needs two things together: a magnetic field that points south (negative Bz) and a fast wind. "
        "Pick a situation, move the three sliders and the forecast model answers at once. Bz is the north-south "
        "direction of the magnetic field carried by the solar wind, in nanotesla (nT).", number="What-if lab")

preset_name = st.segmented_control("Start from", list(scenario.PRESETS), default=DEFAULT, key="lab_preset") or DEFAULT
p = scenario.PRESETS[preset_name]
c1, c2, c3 = st.columns(3)
bz = c1.slider("Bz (nT, negative = south)", -60.0, 30.0, float(p.bz_after), 1.0, key=f"lab_bz_{preset_name}")
speed = c2.slider("Speed (km/s)", 250, 1100, int(p.speed_after), 10, key=f"lab_v_{preset_name}")
density = c3.slider("Density (particles per cm³)", 0.5, 60.0, float(p.density_after), 0.5, key=f"lab_n_{preset_name}")

# the new regime fills the last 1-3 hours of the 3-hour window, as when a CME arrives; quiet preset gets 60 min so sliders act
settings = {**p.as_dict(), "bz_after": bz, "speed_after": speed, "density_after": density,
            "minutes_after": max(int(p.minutes_after), 60)}
next_block = (pd.Timestamp.now(tz="UTC") + pd.Timedelta(minutes=60)).floor("3h") + pd.Timedelta(hours=3)
s = scenario.Scenario(**settings)
raw = scenario.build_window(s)
f = scenario.forecast(ensemble, rules, raw, s.last_kp, next_block)
word, level = verdict(f)

ui.answer_card(label=f"Your scenario · {preset_name.lower()}", verdict=f"{word}: {level}",
               meta=f'likely range Kp {ui.kp_text(f["lo"])} to {ui.kp_text(f["hi"])} · storm probability '
                    f'{f["storm_probability"]:.0%} · {"warning issued" if f["warning"] else "no warning"}',
               kp=f["kp"], kp_note=f'Kp forecast ({f["kp"]:.2f}) · storm line is Kp 5−')

notes = scenario.outside_experience(scenario.window_summary(raw), assets.scenario_reference(), s.last_kp)
if notes:
    ui.note(f"{notes[0][1]}. The forecast extrapolates here and is less reliable.", limit=True)
else:
    ui.note("this is a model of real solar wind, not of every possible one. Combinations the model never saw in "
            "its training years would be flagged here.", limit=True)

grid = grid_for({**settings, "bz_after": 0.0, "speed_after": 0.0}, next_block)
ui.figure("lab-map", "Where is the storm line?",
          charts.sensitivity_map(BZ_GRID, SPEED_GRID, grid, current=(speed, bz)),
          f"Dark areas are storms. Your scenario (the cross) gives Kp {f['kp']:.1f}; the dashed line is the storm "
          f"line, Kp 5−. Below the line (more southward Bz) and to the right (faster wind) the forecast is a storm.",
          "Forecast Kp for each Bz and speed of the new regime; everything else as in your preset. "
          "GRU seed ensemble.", height=430)

ui.h2("Change a real storm")
st.caption("Take the real solar wind of a past storm, change it, and see what the forecast would have said.")
windows = assets.scenario_windows()
names = list(windows["case_names"])
issue = pd.to_datetime(windows["issue_utc"], utc=True)
replay = assets.replay_forecasts().set_index("issue_utc")
storm = st.selectbox("Storm", names, key="lab_real_storm")
idx = np.flatnonzero(windows["case_names"][windows["case"]] == storm)
labels = [f"{issue[i]:%d %b %Y %H:%M} UTC (observed Kp {windows['observed_kp'][i]:.2f})" for i in idx]
peak = int(np.argmax(windows["observed_kp"][idx]))
i = int(idx[labels.index(st.selectbox("Issue time of the forecast", labels, index=peak, key="lab_real_issue"))])
row = replay.loc[issue[i]]
a, b, c = st.columns(3)
bz_f = a.slider("Bz multiplied by (negative flips south and north)", -2.0, 2.0, 1.0, 0.1, key="lab_real_bz")
v_off = b.slider("Speed changed by (km/s)", -300, 300, 0, 10, key="lab_real_v")
n_f = c.slider("Density multiplied by", 0.2, 3.0, 1.0, 0.1, key="lab_real_n")
raw0, filled0 = windows["raw"][i:i + 1].astype(np.float64), windows["filled"][i:i + 1].astype(np.float64)
raw1, filled1 = scenario.modify_window(raw0, filled0, bz_f, v_off, n_f)
f0 = scenario.forecast(ensemble, rules, raw0, row["last_kp"], row["target_block_utc"], filled0)
f1 = scenario.forecast(ensemble, rules, raw1, row["last_kp"], row["target_block_utc"], filled1)
ui.kpis([("Observed", ui.kp_text(row["observed_kp"]), "Kp", "what happened in this block"),
         ("Forecast as issued", ui.kp_text(f0["kp"]), "Kp", "real solar wind"),
         ("With your changes", ui.kp_text(f1["kp"]), "Kp", verdict(f1)[0].lower())])
for _, text in scenario.outside_experience(scenario.window_summary(raw1), assets.scenario_reference(),
                                           row["last_kp"])[:1]:
    st.warning(text + ". The forecast extrapolates and is less reliable.")

with st.expander("Go deeper: do the three networks agree?"):
    base_raw = scenario.build_window(p)
    f_base = scenario.forecast(ensemble, rules, base_raw, p.last_kp, next_block)
    ui.chart(scenario.member_fan(f_base, f, (f"preset: {preset_name.lower()}", "your scenario")), "lab-fan")
    st.caption("The forecast is the mean of three networks trained with different random seeds. A wide spread "
               "means the model is unsure about this scenario.")

st.page_link("modules/replay.py", label="See the forecast through a real storm →")
ui.footer(SOURCES)
