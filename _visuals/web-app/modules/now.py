"""Now: is a geomagnetic storm coming in the next three hours?"""
import streamlit as st

from core import charts, theme
from kit import data, ui

SOURCES = ("Solar wind: NOAA SWPC real-time solar wind (L1). Kp nowcast: GFZ Potsdam (doi:10.5880/Kp.0001). "
           "Hp30/Hp60 training targets: GFZ Potsdam Hpo index.")


@st.fragment(run_every="5min")
def page():
    fc, note = data.current()
    if fc is None:
        ui.hero("Forecast", "Is a storm coming in the next three hours?",
                "The live data cannot be read right now, so there is no forecast at this moment.")
        st.html(f'<p class="ss-note is-limit"><b>Why:</b> {ui.esc(note)} The other pages work without live data: '
                'try the storm replay or the track record.</p>')
        st.page_link("modules/replay.py", label="Watch the forecast through the May 2024 storm →")
        st.page_link("modules/trust.py", label="See how good the forecast was in 2021–2025 →")
        return

    kp, lo, hi, start, end = fc["kp"], fc["lo"], fc["hi"], fc["start"], fc["end"]
    storm = fc["warning"]
    verdict = "Storm warning" if storm else ("Active, but no storm expected" if kp >= 3.5 else "No storm expected")
    level = f'{fc["g"]} {fc["g_words"]}' if fc["g"] else fc["g_words"]
    lede = (f"Our forecast for {start:%H:%M}–{end:%H:%M} UTC is Kp {ui.kp_text(kp)} (Kp runs from 0 to 9 and "
            "measures how disturbed Earth's magnetic field is): "
            + ("a geomagnetic storm is likely." if storm else
               f"{'restless' if kp >= 3.5 else 'calm'} conditions, below the storm line of Kp 5−."))
    ui.hero("Forecast", "Is a storm coming in the next three hours?", lede, number="Now")
    if note:
        st.html(f'<p class="ss-note is-limit"><b>Note:</b> {ui.esc(note)}</p>')

    ui.answer_card(
        label=f"{start:%a %d %b} · {start:%H:%M}–{end:%H:%M} UTC",
        verdict=verdict,
        meta=f'{ui.chip(level, kp)} &nbsp; likely range Kp {ui.kp_text(lo)} to {ui.kp_text(hi)} · '
             f'updated {fc["now"]:%H:%M} UTC',
        kp=kp, kp_note=f"Kp forecast ({kp:.2f})")

    r = fc["r"]
    seeds = sorted(k for k in r if k.startswith("member_"))
    ui.kpis([
        ("Spread of the 3 networks", f"{min(float(r[k]) for k in seeds):.1f}–{max(float(r[k]) for k in seeds):.1f}",
         "Kp", "same GRU trained 3 times with different random starts; the forecast is their mean"),
        ("Hp30 forecast, highest half hour", f'{float(r["hp30_max"]):.1f}', "",
         "like Kp but per 30 min and open-ended; a peak, so usually above Kp. The storm line is for Kp only"),
        ("Hp60 forecast, highest hour", f'{float(r["hp60_max"]):.1f}', "",
         "same, per hour. Both from a second GRU (multi-task), not part of the pre-registered test"),
    ])

    ui.kpis([
        ("Chance of a storm", f'{fc["probability"]:.0%}', "", "storm = Kp 5− or more"),
        ("Warning time", (f'{fc["delay_min"]:.0f}' if fc["delay_min"] == fc["delay_min"] else "–"), "min", "solar wind travel time from L1 to Earth"),
        ("Kp right now", ui.kp_text(fc["window"]["last_kp"]), "", "GFZ nowcast, last finished block"),
        ("Measured", f'{fc["distance_mkm"]:.1f}', "million km", f'towards the Sun, at the L1 point ({ui.esc(fc["source"])})'),
    ])

    blocks = data.blocks_24h(fc)
    ui.figure("kp24", "The last two days, block by block, and the next block",
              charts.kp_timeline(blocks, "", selected=start, now=fc["now"], height=380),
              f"Bars are the Kp that happened; the blue line is what Solar Sentinel forecast one hour ahead. "
              f"The highlighted block is the forecast above: Kp {kp:.1f}, likely between {lo:.1f} and {hi:.1f}.",
              "Kp per 3-hour block. Observed: GFZ nowcast. Forecast: GRU seed ensemble, LightGBM as second opinion.")

    ui.h2("What this level means")
    g_now, _ = theme.g_class(kp)
    i = [lvl for lvl, *_ in theme.IMPACTS].index(g_now)
    rows = [(kp_text, f"{level or 'Below G1'} · {words}", text) for level, words, kp_text, text in theme.IMPACTS]
    ui.steps(rows[i:i + 3], now=0)   # this level and the next two: what would change if it got stronger
    st.caption("Levels after the NOAA SWPC space weather scales (G1 to G5).")

    with st.expander("Go deeper: what did the solar wind look like?"):
        sw = data.solar_wind_24h(fc)
        figs = charts.solar_wind_figures(sw, shade=[data.input_window(fc)], now=fc["now"], height=220)
        st.caption("Shaded: the 180 minutes the forecast reads. Right of the dotted line: measured at L1, "
                   "not yet arrived at Earth.")
        for name in ("field", "speed", "density"):
            ui.chart(figs[name], f"now-sw-{name}")
        st.page_link("modules/why.py", label="Which of these pushed the forecast up or down? →")
    st.page_link("modules/trust.py", label="How does it compare with NOAA's official forecast? Track record →")

    ui.note("the forecast covers only the next 3-hour block. A storm that begins with a sudden turn of the "
            "magnetic field can be seen only once that solar wind reaches L1, about an hour before it hits Earth.",
            limit=True)
    ui.footer(SOURCES)


page()
