"""Storm history: how often does this happen, and what did it do?"""
import pandas as pd
import streamlit as st

from core import assets, storms, theme, ui as core_ui, verification
from kit import ui

SOURCES = ("Historic events: NOAA SWPC and published accounts. Kp of 1995–2017 storms and 2021–2026: GFZ Potsdam "
           "(doi:10.5880/Kp.0001). Storm = Kp 5− or more (NOAA G1).")


@st.cache_data(show_spinner="Finding the storm events...")
def event_table(_data, _keys):
    return storms.storm_events(_data, _keys)


evaluation = core_ui.evaluation()
data = verification.subset(evaluation, "test_2021_2025")
events = event_table(data, core_ui.forecast_keys())

may24 = evaluation[pd.to_datetime(evaluation["target_block_utc"]).dt.strftime("%Y-%m") == "2024-05"]
may24_kp = float(may24["observed_kp"].max())
ui.hero("Story", "How often does this happen, and what did it do?",
        f"Minor storms come about once a week ({len(events)} in 2021–2025); strong ones are rare. "
        f"The strongest, in May 2024, reached Kp {ui.kp_text(may24_kp)}. Earlier ones switched off power grids "
        "and telegraphs.", number="Storm history")


def g_chip(kp):
    return ui.chip(theme.g_class(kp)[0] or "below G1", kp)


# (sort date, label, title, text, chip); the Kp index only exists since 1932, so older chips are estimates
documented = [
    ("1859-09-01", "Sep 1859", "Carrington storm", "The strongest storm on record. Aurora was seen as far south as the "
     "Caribbean, and telegraph machines sparked.", ui.chip("estimated G5", state="storm")),
    ("1921-05-14", "May 1921", "Railroad storm", "Telegraph and railway signals failed across the US and Europe.",
     ui.chip("estimated G5", state="storm")),
    ("1972-08-04", "Aug 1972", "Faster than forecast", "A solar cloud crossed the Sun-Earth distance in under 15 "
     "hours instead of the usual two to three days. Sea mines exploded off Vietnam.", ""),
    ("1989-03-13", "Mar 1989", "Québec blackout", "Ground currents tripped the grid. Millions of people lost power "
     "for about nine hours.", ui.chip("G5", state="storm")),
    ("2012-07-23", "Jul 2012", "Near miss", "A cloud as fast as the 1859 one crossed Earth's orbit, but Earth was "
     "elsewhere. A spacecraft measured it.", ui.chip("missed Earth", state="quiet")),
    ("2024-05-10", "May 2024", "Aurora over Germany", "The strongest storm in two decades. Aurora was seen far south "
     "of its usual range.", g_chip(may24_kp)),
]
# the project's own list (outside the test years)
own = [(s["window_start_utc"][:10], pd.Timestamp(s["window_start_utc"]).strftime("%b %Y"), s["name"].split(",")[0],
        f"Highest Kp {ui.kp_text(s['observed_max_kp'])} in the project data, {s['storm_blocks']} storm blocks.",
        g_chip(s["observed_max_kp"])) for s in assets.historic_storms()]
rows = sorted(documented + own, key=lambda r: r[0])

ui.h2("The big ones")
ui.steps([(label, title, text, chip) for _, label, title, text, chip in rows])
st.caption("Before 1932 there is no Kp index: the G levels of 1859 and 1921 are estimates from later studies. "
           "G scale: G1 minor to G5 extreme (NOAA SWPC).")

ui.h2("The storms in our data, 2021–2025")
ui.figure("calendar", "Every day since 2021, darkest hue = strongest block",
          storms.storm_calendar(evaluation),
          f"{len(events)} storm events (Kp 5− or more) in 2021–2025; each dark cell is a day with a strong block.",
          "Daily maximum of the observed Kp. GFZ Potsdam.")
ui.figure("ridge", "The twelve strongest storms of 2021–2025",
          storms.storm_ridgeline(data, events),
          f"The strongest block reached Kp {ui.kp_text(events['max_kp'].max())}. Bars are the observed Kp, the line "
          "is the Solar Sentinel forecast.",
          "Observed Kp per 3-hour block: GFZ Potsdam. Forecast: GRU seed ensemble.")

with st.expander("Go deeper: how are the storm events counted?"):
    st.write("A storm event is a run of consecutive 3-hour blocks with Kp of 5− or more. The older storms of the list "
             "above were forecast with networks that never saw those years, so they can be replayed fairly.")
    st.page_link("modules/replay.py", label="Replay a storm block by block →")

ui.footer(SOURCES)
