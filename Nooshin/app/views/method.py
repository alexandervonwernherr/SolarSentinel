"""Method and data sources."""
import streamlit as st

from core import ui

ui.page_header("Method & data",
               "How the forecast is made: the data, the models, how they were tested and where their limits are.")

ui.section("From the Sun to the forecast", "The path of the data, from the spacecraft at L1 to the forecast of the "
                                           "next 3-hour block.")
st.graphviz_chart("""
digraph G {
  rankdir=LR; bgcolor="transparent"; nodesep=0.35; ranksep=0.45;
  node [shape=box, style="rounded,filled", fontname="Helvetica", fontsize=12, color="#c9d3e6", fillcolor="#f5f8ff",
        fontcolor="#1d3461", penwidth=1.4];
  edge [color="#2f5597", penwidth=1.4, arrowsize=0.8];
  L1 [label="Solar wind at L1\\n1-minute field and plasma\\n(OMNI for training, NOAA real time live)",
      fillcolor="#fff4d6", color="#f6b70f"];
  BS [label="Shift to Earth's bow shock\\n~40-60 min ahead"];
  W [label="180-minute window\\n15 channels + Kp of last block\\n+ season and time of day"];
  GRU [label="GRU seed ensemble\\n3 networks, 45k parameters each", fillcolor="#dbe9fb", color="#257de0"];
  MT [label="Multi-task GRU\\nHp30, Hp60, SYM-H, AE", fillcolor="#e3f6ee", color="#23b37a"];
  LG [label="LightGBM\\n68 physical features", fillcolor="#fde7dc", color="#f47230"];
  OUT [label="Kp of the next 3-hour block\\n80% interval, storm probability,\\nwarning (Kp >= 5-)",
       fillcolor="#1d3461", color="#1d3461", fontcolor="white"];
  L1 -> BS -> W; W -> GRU -> OUT; W -> MT; W -> LG; MT -> OUT [style=dashed]; LG -> OUT [style=dashed];
}
""", width="stretch")

ui.section("What is forecast")
st.markdown("""
The **Kp index** measures global geomagnetic disturbance on a scale from 0 to 9 in thirds (5−, 5o, 5+, ...). A
**geomagnetic storm** is Kp ≥ 5− (NOAA scale G1, up to G5 for Kp 9). Storms disturb power grids, satellite operations,
GNSS positioning and HF radio. The forecast is for the 3-hour block that starts one hour after the forecast is issued.
""")

ui.section("Data")
st.markdown("""
- **Solar wind**: NASA OMNI 1-minute data 1995–2026, time-shifted to Earth's bow shock nose, for training and testing;
  NOAA SWPC real-time solar wind for the live forecast.
- **Kp**: GFZ Potsdam, definitive values for training and scoring, the nowcast for live inputs
  ([doi:10.5880/Kp.0001](https://doi.org/10.5880/Kp.0001)). Hp30/Hp60 also from GFZ, SYM-H and AE from WDC Kyoto.
""")

ui.section("How the models were built and tested")
st.markdown("""
- **Time-blocked design**: training 1995–2015 (cross-validation in 3-year folds with 3-day purges), validation
  2016–2020 for every choice and threshold, test 2021–2025 used once, and 2026 as an unseen holdout.
- **Gap handling** with explicit masks; forecasts are only issued with at least 144 of 180 complete minutes.
- **Models compared**: persistence, climatology, Newell coupling regression, LightGBM, TCN, GRU, PatchTST,
  multi-task GRU, Chronos-2 and TabPFN-2 foundation models. The best, a mean of three GRUs trained with different
  random seeds, is shown here.
- **Uncertainty**: 10/50/90% quantiles, calibrated by conformal prediction to an 80% interval.
- **Pre-registered evaluation**: hypotheses, metrics and the bootstrap were fixed and fingerprinted (SHA-256) before
  any test score was computed.
""")

ui.section("Honest limits")
st.markdown("""
- About one hour of warning: storms start when the southward field reaches Earth, and the forecast can only see it
  once it has passed L1.
- Peaks of the strongest storms are underestimated, and the interval is too narrow in storms.
- Live data are real-time quality, propagated with a simple flat-front model.
""")
