"""Storm replay: a past storm block by block, exactly as the forecasts were issued, with a play button."""
import numpy as np
import pandas as pd
import streamlit as st

from core import assets, charts, replay, ui

ui.page_header("Storm replay",
               "Press ▶ Play to watch a storm unfold as the forecasts were issued: each forecast was made about one hour "
               "before its block from the solar wind measured until then, and the observed Kp appears once a block is "
               "over. The test storms 2021–2026 were never seen in training; the historic storms are shown with "
               "out-of-fold forecasts (made by networks that did not see those years).")

featured = assets.featured_storms()
historic = assets.historic_storms()
events = assets.storm_events()
source = st.segmented_control("Storms", ["Featured storms 2024–2026", "Every storm 2021–2026", "Historic storms 1995–2017"],
                              default="Featured storms 2024–2026", key="replay_source") or "Featured storms 2024–2026"

if source == "Featured storms 2024–2026":
    names = [s["name"] for s in featured]
    name = st.selectbox("Storm", names, key="replay_featured")
    storm = featured[names.index(name)]
    start, end = pd.Timestamp(storm["window_start_utc"]), pd.Timestamp(storm["window_end_utc"])
    data, solar_wind = assets.replay_forecasts(), assets.replay_solar_wind()
elif source == "Every storm 2021–2026":
    events = events.sort_values("onset_utc", ascending=False)
    labels = [f"{e['onset_utc']:%d %b %Y %H:%M} UTC · {e['class']} · max Kp {e['max_kp']:.2f} · "
              f"{e['blocks']} storm blocks" for _, e in events.iterrows()]
    choice = st.selectbox(f"Storm ({len(events)} events, newest first)", labels, key="replay_event")
    event = events.iloc[labels.index(choice)]
    start = event["onset_utc"] - pd.Timedelta(hours=24)
    end = event["onset_utc"] + pd.Timedelta(hours=3 * int(event["blocks"]) + 48)
    name = f"storm of {event['onset_utc']:%d %b %Y}"
    data, solar_wind = assets.replay_forecasts(), assets.replay_solar_wind()
else:
    names = [s["name"] for s in historic]
    name = st.selectbox("Storm", names, key="replay_historic")
    storm = historic[names.index(name)]
    start, end = pd.Timestamp(storm["window_start_utc"]), pd.Timestamp(storm["window_end_utc"])
    data = assets.history_forecasts()
    data = data[data["event"] == name]
    solar_wind = assets.history_solar_wind()

blocks = data[(data["target_block_utc"] >= start) & (data["target_block_utc"] < end)].sort_values("target_block_utc")
if blocks.empty:
    st.warning("No forecasts in this window.")
    st.stop()

observed, forecast_kp = blocks["observed_kp"].to_numpy(), blocks["gru_kp"].to_numpy()
storm_blocks = blocks["storm"].astype(bool).to_numpy()
warned = blocks["gru_warning"].astype(bool).to_numpy()
a, b, c, d = st.columns(4)
a.metric("highest observed Kp", f"{np.nanmax(observed):.2f}")
b.metric("highest forecast Kp", f"{np.nanmax(forecast_kp):.2f}")
c.metric("storm blocks with a warning", f"{int((storm_blocks & warned).sum())} of {int(storm_blocks.sum())}")
d.metric("RMSE in this window", f"{np.sqrt(np.nanmean((forecast_kp - observed) ** 2)):.2f}")

ui.section("Kp block by block", "Forecast with its 80% interval and warnings; the observed Kp appears once a block "
                                "is over.")
ui.show(replay.kp_animation(blocks, f"<b>Storm replay, {name}</b>: Kp block by block"), key="replay_kp")
ui.section("The solar wind that drove it", "Measured up to each issue time; the shaded part is the 3-hour input "
                                          "window of that forecast.")
quantity = st.radio("Solar wind", list(replay.QUANTITIES), format_func=lambda q: replay.QUANTITIES[q][0],
                    horizontal=True, key="replay_quantity")
ui.show(replay.solar_wind_animation(solar_wind, blocks, quantity), key="replay_wind")
st.caption("The two animations have their own play buttons; their sliders use the same issue times.")

with st.expander("The whole window at once (static)"):
    ui.show(charts.kp_timeline(blocks.assign(persistence_kp=blocks.get("persistence_kp")),
                               f"<b>{name}</b>: observed Kp and forecasts", show_persistence="persistence_kp" in blocks),
            key="replay_static")

ui.section("Downloads")
ui.download_table(blocks.reset_index(drop=True), "Forecasts of this window (CSV)",
                  f"solarsentinel_replay_{start:%Y%m%d}.csv", "dl_replay")
window_wind = solar_wind[(solar_wind["time_utc"] >= start - pd.Timedelta(hours=4)) & (solar_wind["time_utc"] <= end)]
ui.download_table(window_wind.reset_index(drop=True), "Solar wind of this window, 5-minute values (CSV)",
                  f"solarsentinel_replay_solar_wind_{start:%Y%m%d}.csv", "dl_replay_wind")
