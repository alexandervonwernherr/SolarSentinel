"""Storms: every geomagnetic storm of the test years and how each forecast caught it."""
import pandas as pd
import streamlit as st

from core import assets, storms, ui, verification

ui.page_header("Storms 2021–2026",
               "A storm event is a run of consecutive 3-hour blocks with observed Kp of at least 5− (NOAA G1). An event "
               "counts as detected if a forecast warned in any of its blocks, and its onset as warned in time if the "
               "warning came for its first block. A false-alarm episode is a run of warnings with no storm block within "
               "two blocks (6 hours) before or after.")

evaluation = ui.evaluation()
data = verification.subset(evaluation, "test_2021_2025")
keys = ui.forecast_keys()


@st.cache_data(show_spinner="Finding the storm events and their detection...")
def event_tables():
    events = storms.storm_events(data, keys)
    return events, storms.event_summary(events, data, keys)


events, summary = event_tables()
with_warning = list(summary.index)
best = summary.loc["GRU, seed ensemble"]
a, b, c, d = st.columns(4)
a.metric("storm events 2021–2025", f"{len(events)}")
b.metric("detected by the GRU ensemble", f"{best['events detected']:.0%}")
c.metric("onsets warned in time", f"{best['onsets detected']:.0%}")
d.metric("false-alarm episodes", f"{best['false-alarm episodes']:.0f}")

ui.section("Storm calendar")
ui.show(storms.storm_calendar(evaluation), key="storms_calendar")
ui.section("The twelve strongest storms", "Observed Kp (bars) and the forecast of the GRU seed ensemble, from one day "
                                          "before the onset to 60 hours after.")
ui.show(storms.storm_ridgeline(data, events), key="storms_ridgeline")

ui.section("Which forecasts caught which storms",
           "UpSet plot: every combination of forecasts that detected the same events. Choose up to six forecasts.")
chosen = ui.choose_forecasts(with_warning, "storms_forecasts",
                             default=["GRU, seed ensemble", "LightGBM", "TCN", "PatchTST", "TabPFN-2, tabular features"])
ui.show(storms.detection_upset(events, chosen), key="storms_upset")
ui.show(storms.warning_delay(events, chosen), key="storms_delay")

ui.section("How alike are the errors?", "Correlation of the Kp errors of all forecasts, ordered so that similar "
                                        "forecasts stand next to each other.")
storms_only = st.toggle("Storm blocks only", key="storms_only")
ui.show(storms.error_correlation(data, keys, storms_only=storms_only), key="storms_correlation")

ui.section("Detection of every forecast")
table = summary.assign(**{"events detected": summary["events detected"] * 100,
                          "onsets detected": summary["onsets detected"] * 100}).rename(
    columns={"events detected": "events detected (%)", "onsets detected": "onsets warned in time (%)"})
st.dataframe(table.sort_values("events detected (%)", ascending=False).round(1))

ui.section("Downloads")
ui.download_table(events, "Every storm event with its detection by each forecast (CSV)",
                  "solarsentinel_storm_events.csv", "dl_events")
ui.download_table(table, "Detection summary of every forecast (CSV)", "solarsentinel_detection_summary.csv",
                  "dl_detection")
