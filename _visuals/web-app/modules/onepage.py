"""Variant B: the whole app as one scrolling page, in the order of a talk.
Answer now -> aurora -> why it happens -> can I trust it -> May 2024 -> how it was built."""
import pandas as pd
import streamlit as st

from core import assets, aurora, charts
from kit import data, ui

BEST, PERS = "GRU, seed ensemble", "Persistence"
SOURCES = ("Live: NOAA SWPC real-time solar wind (L1), GFZ Kp nowcast (doi:10.5880/Kp.0001). Test: 2021–2025, never "
           "seen in training. Replay: NASA OMNI. Aurora limits: NOAA SWPC space weather scales.")
CHAPTERS = [("now", "Now"), ("aurora", "Aurora"), ("why", "Sun to Earth"), ("trust", "Track record"),
            ("may2024", "May 2024"), ("method", "How it was built")]


def anchor(key, kicker, title):
    st.html(f'<div id="{key}" style="scroll-margin-top:72px"></div>'
            f'<p class="ss-kicker" style="margin:56px 0 0">{ui.esc(kicker)}</p>')
    ui.h2(title)


ui.hero("Solar Sentinel", "Will a geomagnetic storm hit Earth in the next hours?",
        "One page, six stops: the live forecast, where the aurora shows, why storms happen, how good the forecast "
        "was on five unseen years, how it handled the storm of May 2024, and how it was built.",
        number="One page")
st.html('<nav class="ss-toc">' + "".join(f'<a href="#{k}">{i}&nbsp;·&nbsp;{t}</a>'
                                         for i, (k, t) in enumerate(CHAPTERS, 1)) + "</nav>")

# 1 -- the answer now ------------------------------------------------------------------------------------------------
anchor("now", "1 · Now", "Is a storm coming?")
fc, note = data.current()
if fc is None:
    st.html(f'<p class="ss-note is-limit"><b>No live forecast right now:</b> {ui.esc(note)}</p>')
    anchor("aurora", "2 · Aurora", "Where could the aurora be seen?")
    st.write("The aurora map needs the live forecast; it returns as soon as the real-time data do.")
else:
    kp, lo, hi, start, end = fc["kp"], fc["lo"], fc["hi"], fc["start"], fc["end"]
    verdict = "Storm warning" if fc["warning"] else ("Active, but no storm expected" if kp >= 3.5
                                                      else "No storm expected")
    level = f'{fc["g"]} {fc["g_words"]}' if fc["g"] else fc["g_words"]
    if note:
        st.html(f'<p class="ss-note is-limit"><b>Note:</b> {ui.esc(note)}</p>')
    ui.answer_card(label=f"{start:%a %d %b} · {start:%H:%M}–{end:%H:%M} UTC", verdict=verdict,
                   meta=f'{ui.chip(level, kp)} &nbsp; likely range Kp {ui.kp_text(lo)} to {ui.kp_text(hi)}',
                   kp=kp, kp_note=f"Kp forecast ({kp:.2f})")
    st.write("Kp runs from 0 to 9 and measures how disturbed Earth's magnetic field is; from Kp 5− it counts as a "
             "storm. The forecast comes from the solar wind measured at L1, 1.5 million km towards the Sun, about "
             "an hour before that wind reaches Earth.")

    # 2 -- aurora ----------------------------------------------------------------------------------------------------
    anchor("aurora", "2 · Aurora", "Where could the aurora be seen?")
    middle = start + pd.Timedelta(minutes=90)
    with ui.figure_panel("one-aurora", "Chance of seeing the aurora, middle of the block (drag the globe to turn it)"):
        ui.chart(ui.aurora_layout(aurora.aurora_map(kp, lo, hi, fc["quantiles"], middle, "Europe"), height=760),
                 "one-aurora")
    st.page_link("modules/aurora.py", label="North America and every city →")

# 3 -- why ------------------------------------------------------------------------------------------------------------
anchor("why", "3 · Sun to Earth", "Why does a storm happen?")
ui.steps([
    ("1 to 3 days", "A cloud leaves the Sun", "A twisted magnetic field on the Sun snaps and throws a cloud of gas "
                                              "(a CME) into space."),
    ("About 1 hour", "It passes L1", "Spacecraft 1.5 million km upstream measure its speed, density and magnetic "
                                     "field. That hour is our warning time."),
    ("Bz south", "The door opens", "If the cloud's field points south, it joins Earth's field and pours energy in."),
    ("Kp 5− and more", "A storm", "Power grids, satellites and GPS feel it, and the aurora moves south."),
], now=1)
ui.clip("clip2_bz_door", "Field pointing south meets Earth's field and the field lines join.")
st.page_link("modules/story.py", label="The full story in four clips →")

# 4 -- trust ----------------------------------------------------------------------------------------------------------
anchor("trust", "4 · Track record", "Can I trust it?")
scores = assets.finding("scores_test_2021_2025_ci95")
rmse = scores[scores["metric"] == "RMSE of Kp, all forecasts"].set_index("forecast")["value"]
events = assets.finding("storm_event_summary").rename(columns={"Unnamed: 0": "forecast"}).set_index("forecast")
ui.kpis([
    ("Error vs. \"Kp stays the same\"", f"{1 - rmse[BEST] / rmse[PERS]:.0%}", "smaller",
     f"RMSE {rmse[BEST]:.2f} against {rmse[PERS]:.2f} Kp, test years 2021–2025"),
    ("Storm events detected", f'{events.loc[BEST, "events detected"]:.0%}', "",
     f'"Kp stays the same" finds {events.loc[PERS, "events detected"]:.0%}'),
    ("False alarms", "about half", "", "of warned blocks did not reach Kp 5− (false alarm ratio 0.49)"),
])
ui.figure("one-ranking", f"All {len(rmse)} forecasts, ordered by error", charts.ranking(scores),
          f"The best forecast has an RMSE of {rmse[BEST]:.2f}; repeating the last Kp has {rmse[PERS]:.2f}. "
          "Whiskers are 95% intervals.", "Test 2021–2025, paired moving-block bootstrap.")
st.page_link("modules/trust.py", label="Errors by storm strength and the NOAA comparison →")

# 5 -- May 2024 -------------------------------------------------------------------------------------------------------
anchor("may2024", "5 · Replay", "Would it have warned in May 2024?")
storm = next((s for s in assets.featured_storms() if "May 2024" in s["name"]), None)
if storm:
    t0, t1 = pd.Timestamp(storm["window_start_utc"]), pd.Timestamp(storm["window_end_utc"])
    replay = assets.replay_forecasts()
    blocks = replay[(replay["target_block_utc"] >= t0) & (replay["target_block_utc"] < t1)]
    stormy, warned = blocks["storm"].astype(bool), blocks["gru_warning"].astype(bool)
    ui.figure("one-may", "Forecast and observed Kp, block by block",
              charts.kp_timeline(blocks.sort_values("target_block_utc"), "", show_persistence="persistence_kp" in blocks),
              f"It warned in {int((stormy & warned).sum())} of the {int(stormy.sum())} storm blocks. The peak of "
              f"Kp {ui.kp_text(blocks['observed_kp'].max())} was underestimated, as for most of the strongest storms.",
              "Forecasts as issued about one hour before each block; observed Kp from GFZ Potsdam.")
    st.page_link("modules/replay.py", label="Play the storm block by block →")

# 6 -- method ---------------------------------------------------------------------------------------------------------
anchor("method", "6 · How it was built", "From 31 years of data to a live forecast")
ui.steps([
    ("1", "Data", "Minute-by-minute solar wind (NASA OMNI) and official Kp (GFZ Potsdam), 1995–2026."),
    ("2", "Rules first", "Hypotheses and scores were written down before any test score existed."),
    ("3", "10 models, 3 baselines", "Trees, sequence networks and foundation models on the same blocks."),
    ("4", "Live", f"The best, a GRU ensemble, runs on NOAA real-time data every 5 minutes. "
                  f"RMSE {rmse[BEST]:.2f} Kp on 2021–2025."),
], now=3)
st.page_link("modules/method.py", label="Method and hypotheses →")

ui.note("the forecast covers only the next 3-hour block, and the strongest storms are underestimated.", limit=True)
ui.footer(SOURCES)
