"""Data: what data went into Solar Sentinel?"""
import numpy as np
import plotly.graph_objects as go
import streamlit as st

from core import theme, verification
from core import ui as core_ui
from kit import ui

SOURCES = ("NASA OMNI (spdf.gsfc.nasa.gov), GFZ Potsdam Kp, Hp30 and Hp60 (doi:10.5880/Kp.0001), WDC Kyoto SYM-H "
           "and AE, NOAA SWPC real-time solar wind and 3-day forecast.")

test = verification.subset(core_ui.evaluation(), "test_2021_2025")
kp = test["observed_kp"].dropna()
thirds = (kp * 3).round().astype(int).value_counts().sort_index()
storm_share = (kp >= ui.STORM_KP - 1e-9).mean()

ui.hero("Behind it", "What data went in?",
        "The solar wind measured by spacecraft at L1 since 1995, and the Kp index measured on the ground. "
        "Models learned from 1995–2015 and were scored on years they had never seen.", number="Data")

ui.kpis([
    ("Solar wind record", "1995–2026", "", "NASA OMNI, one value per minute"),
    ("Kp record", "1995–2026", "", "GFZ Potsdam, one value per 3 hours"),
    ("Test blocks", f"{len(kp):,}", "", "3-hour blocks of 2021–2025, never used in training"),
    ("Storm blocks", f"{storm_share:.1%}", "", "of the test blocks have Kp 5− or more"),
])

ui.h2("Where the numbers come from")
ui.steps([
    ("Training and test", "NASA OMNI", "Solar wind speed, density and magnetic field (Bz), one value per minute, "
                                        "shifted to Earth's bow shock, 1995–2026."),
    ("Target", "GFZ Kp", "The Kp index of geomagnetic disturbance, 0 to 9 in thirds. Final values for training and "
                         "scoring, the nowcast for live use. Hp30 and Hp60 come from GFZ as well."),
    ("Extra targets", "WDC Kyoto", "SYM-H and AE, two further measures of how disturbed Earth's field is. Extra "
                                     "training targets for one model variant, not inputs."),
    ("Live", "NOAA RTSW", "The real-time solar wind from the spacecraft at L1, the input of the live forecast."),
    ("Comparison", "NOAA SWPC", "The official 3-day Kp forecast, used as the yardstick in the track record."),
])

ui.h2("How the years were split")
ui.steps([
    ("1995–2015", "Training", "The models learn here (cross-validation in 3-year folds)."),
    ("2016–2020", "Validation", "Every choice and threshold was set here."),
    ("2021–2025", "Test", "Used once, for the final score."),
    ("2026", "Holdout", "An unseen year, kept apart."),
], now=2)

fig = go.Figure(go.Bar(x=[t / 3 for t in thirds.index], y=thirds.values, width=0.3,
                       marker_color=[theme.kp_colour(t / 3) for t in thirds.index],
                       customdata=[ui.kp_text(t / 3) for t in thirds.index],
                       hovertemplate="Kp %{customdata}: %{y:,} blocks<extra></extra>"))
fig.update_layout(xaxis_title="observed Kp", yaxis_title="3-hour blocks (log scale)", yaxis_type="log", yaxis_tickvals=[1, 10, 100, 1000, 10000], bargap=0.1,
                  height=360, showlegend=False)
fig.add_vline(x=ui.STORM_KP - 1 / 6, line_dash="dot", line_color=theme.WARNING,
              annotation_text="storm line, Kp 5−", annotation_position="top right")
ui.figure("kpdist", "How strong was Earth's field disturbance in 2021–2025?", fig,
          f"Most blocks are quiet, and only {storm_share:.1%} of {len(kp):,} blocks reach the storm line of Kp 5−. "
          "That is why storms are hard to forecast: there are few examples.",
          "Observed Kp per 3-hour block, test years 2021–2025. GFZ Potsdam.")

with st.expander("Go deeper: how is the live data prepared?"):
    st.write("The solar wind at L1 is shifted by its travel time to Earth's bow shock, about 40 to 60 minutes. "
             "A forecast needs at least 144 of the last 180 minutes to be complete; otherwise none is issued.")
    st.page_link("modules/method.py", label="How was it built? →")

st.html('<p class="ss-note"><b>Credits:</b> Models, evaluation and the original web app: Nooshin. '
        'Real-time data pipeline: Alex.</p>')
ui.footer(SOURCES)
