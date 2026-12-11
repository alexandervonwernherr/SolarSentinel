"""Storm replay: would the forecast have warned in May 2024?"""
import numpy as np
import pandas as pd
import streamlit as st

from core import assets, replay, ui as core_ui
from kit import ui

SOURCES = ("Forecasts: Solar Sentinel GRU seed ensemble, issued about one hour before each block. Observed Kp: GFZ "
           "Potsdam (doi:10.5880/Kp.0001). Solar wind: NASA OMNI (replay) at Earth's bow shock.")
SOURCE_OPTIONS = ["Featured storms 2024–2026", "Every storm 2021–2026", "Historic storms 1995–2017 (training years)"]


@st.cache_data(show_spinner=False)
def featured_blocks(name):
    """Forecast blocks of one featured storm (cached: the tables are large)."""
    storm = next(s for s in assets.featured_storms() if s["name"] == name)
    start, end = pd.Timestamp(storm["window_start_utc"]), pd.Timestamp(storm["window_end_utc"])
    data = assets.replay_forecasts()
    return data[(data["target_block_utc"] >= start) & (data["target_block_utc"] < end)].sort_values("target_block_utc")


def counts(blocks):
    storm, warned = blocks["storm"].astype(bool), blocks["gru_warning"].astype(bool)
    return int((storm & warned).sum()), int(storm.sum())


featured = [s["name"] for s in assets.featured_storms()]
default = next((n for n in featured if "May 2024" in n), featured[0])
hit, total = counts(featured_blocks(default))
ui.hero("Evidence", f"Would it have warned in {default}?",
        f"{'Yes' if hit else 'No'}: in {default} the forecast warned in {hit} of the {total} blocks that reached storm level "
        f"(Kp 5− or more; Kp is the 0 to 9 index of how much Earth's magnetic field is disturbed, one value per "
        f"3 hours). The replay below shows each forecast as it was issued, about one hour before its block.",
        number="Storm replay")

# -- selector directly above the figure ---------------------------------------------------------------------------
source = st.segmented_control("Which storms?", SOURCE_OPTIONS, default=SOURCE_OPTIONS[0], key="replay_source") \
    or SOURCE_OPTIONS[0]
if source == SOURCE_OPTIONS[0]:
    name = st.selectbox("Storm", featured, index=featured.index(default), key="replay_featured")
    blocks, solar_wind = featured_blocks(name), assets.replay_solar_wind()
elif source == SOURCE_OPTIONS[1]:
    events = assets.storm_events().sort_values("onset_utc", ascending=False)
    labels = [f"{e['onset_utc']:%d %b %Y %H:%M} UTC · {e['class']} · max Kp {e['max_kp']:.2f}"
              for _, e in events.iterrows()]
    event = events.iloc[labels.index(st.selectbox(f"Storm ({len(events)} events, newest first)", labels,
                                                  key="replay_event"))]
    name = f"the storm of {event['onset_utc']:%d %b %Y}"
    start = event["onset_utc"] - pd.Timedelta(hours=24)
    end = event["onset_utc"] + pd.Timedelta(hours=3 * int(event["blocks"]) + 48)
    data = assets.replay_forecasts()
    blocks = data[(data["target_block_utc"] >= start) & (data["target_block_utc"] < end)].sort_values("target_block_utc")
    solar_wind = assets.replay_solar_wind()
else:
    historic = assets.historic_storms()
    names = [s["name"] for s in historic]
    name = st.selectbox("Storm", names, key="replay_historic")
    storm = historic[names.index(name)]
    start, end = pd.Timestamp(storm["window_start_utc"]), pd.Timestamp(storm["window_end_utc"])
    data = assets.history_forecasts()
    data = data[data["event"] == name]
    blocks = data[(data["target_block_utc"] >= start) & (data["target_block_utc"] < end)].sort_values("target_block_utc")
    solar_wind = assets.history_solar_wind()

if blocks.empty:
    st.warning("No forecasts in this window.")
    ui.footer(SOURCES)
    st.stop()

observed, fc_kp = blocks["observed_kp"].to_numpy(), blocks["gru_kp"].to_numpy()
hit, total = counts(blocks)
peak_obs, peak_fc = np.nanmax(observed), np.nanmax(fc_kp)
t0 = blocks["target_block_utc"].min()
rmse = np.sqrt(np.nanmean((fc_kp - observed) ** 2))

ui.answer_card(label=f"{name} · {t0:%d %b %Y}",
               verdict=f"Warned in {hit} of {total} storm blocks" if total else "No block reached storm level",
               meta=f"Peak forecast Kp {ui.kp_text(peak_fc)} · typical error {rmse:.2f} Kp in this window",
               kp=peak_obs, kp_note=f"highest observed Kp ({peak_obs:.2f})")

ui.figure("replay-kp", "Kp block by block: forecast and what happened",
          replay.kp_animation(blocks, ""),
          f"Press play. The highest Kp observed was {peak_obs:.1f}, the highest we forecast {peak_fc:.1f}. "
          "The shaded band is the likely range (80 % interval); the observed bar appears once its block is over.",
          SOURCES.split(" Solar wind")[0], height=520)

with ui.figure_panel("replay-wind", "The solar wind behind it"):
    quantity = st.radio("Solar wind", list(replay.QUANTITIES), format_func=lambda q: replay.QUANTITIES[q][0],
                        horizontal=True, key="replay_quantity",
                        help="Newell coupling combines speed, field strength and direction into one number for how "
                             "much energy the solar wind can pass into Earth's field.")
    ui.chart(replay.solar_wind_animation(solar_wind, blocks, quantity), "replay-wind")
    st.html('<p class="ss-fig__take"><b>Takeaway:</b> Bz (the north-south direction of the magnetic field in the solar '
            'wind) turning south and a high speed open the door for a storm. The shaded part is the 3 hours each '
            'forecast reads.</p><p class="ss-fig__source">Solar wind measured at L1, 1.5 million km towards the Sun, '
            'shifted to Earth. NASA OMNI.</p>')

with st.expander("Go deeper: the whole window at once, and downloads"):
    from core import charts
    ui.chart(charts.kp_timeline(blocks, "", show_persistence="persistence_kp" in blocks), "replay-static")
    st.caption("Persistence = the last finished Kp repeated, the bar a forecast has to beat.")
    core_ui.download_table(blocks.reset_index(drop=True), "Forecasts of this window (CSV)",
                           f"solarsentinel_replay_{t0:%Y%m%d}.csv", "dl_replay")
    lo, hi = t0 - pd.Timedelta(hours=4), blocks["target_block_utc"].max()
    wind = solar_wind[(solar_wind["time_utc"] >= lo) & (solar_wind["time_utc"] <= hi)]
    core_ui.download_table(wind.reset_index(drop=True), "Solar wind of this window, 5-minute values (CSV)",
                           f"solarsentinel_replay_solar_wind_{t0:%Y%m%d}.csv", "dl_replay_wind")

ui.note("a replay shows one storm at a time. How well the forecast did over five whole years is on the track record page.")
st.page_link("modules/trust.py", label="Can I trust it? The track record →")
ui.footer(SOURCES)
