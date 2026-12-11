"""Phone page: the answer, the aurora map and what it means. Phones get only this page."""
import pandas as pd
import streamlit as st

from core import aurora, theme
from kit import data, ui

GERMANY = ["Hamburg", "Berlin"]


@st.fragment(run_every="5min")
def page():
    fc, note = data.current()
    if fc is None:
        ui.hero("Forecast", "Is a storm coming?", "The live data cannot be read right now.")
        st.html(f'<p class="ss-note is-limit"><b>Why:</b> {ui.esc(note)}</p>')
        st.link_button("Open the full site", "/?view=desktop", width="stretch")
        return

    kp, lo, hi, start, end = fc["kp"], fc["lo"], fc["hi"], fc["start"], fc["end"]
    storm = fc["warning"]
    verdict = "Storm warning" if storm else ("Active, but no storm expected" if kp >= 3.5 else "No storm expected")
    level = f'{fc["g"]} {fc["g_words"]}' if fc["g"] else fc["g_words"]
    ui.hero("Forecast", "Is a storm coming?",
            f"Kp {ui.kp_text(kp)} for {start:%H:%M}–{end:%H:%M} UTC. "
            + ("A geomagnetic storm is likely." if storm else "No geomagnetic storm expected."))
    ui.answer_card(label=f"{start:%a %d %b} · {start:%H:%M}–{end:%H:%M} UTC", verdict=verdict,
                   meta=f'{ui.chip(level, kp)} &nbsp; likely range Kp {ui.kp_text(lo)} to {ui.kp_text(hi)}',
                   kp=kp, kp_note=f"Kp ({kp:.2f})", scale=False)

    middle = start + pd.Timedelta(minutes=90)
    cities = aurora.city_table(kp, lo, hi, fc["quantiles"], middle).set_index("city")
    ui.kpis([("Chance of a storm", f'{fc["probability"]:.0%}', "", "storm = Kp 5− or more"),
             ("Warning time", (f'{fc["delay_min"]:.0f}' if fc["delay_min"] == fc["delay_min"] else "–"), "min", "from L1 to Earth"),
             ("Aurora in Hamburg", f'{cities.loc["Hamburg", "chance (%)"]:.0f}', "%", "chance of seeing it"),
             ("Aurora in Berlin", f'{cities.loc["Berlin", "chance (%)"]:.0f}', "%", "chance of seeing it")])

    fig = aurora.aurora_map(kp, lo, hi, fc["quantiles"], middle, "Europe")
    fig.update_geos(domain=dict(x=[0, 1], y=[0, 1]), projection_scale=1.8, projection_rotation_lat=58, center_lat=58)
    for t in fig.select_traces(selector=dict(mode="markers+text")):   # label only cities worth a look
        t.text = [s if not s.endswith(" 0%") or s.split()[0] in GERMANY else "" for s in t.text]
    fig.update_layout(width=None, height=320, margin=dict(l=0, r=0, t=0, b=0), showlegend=False)
    fig.update_geos(domain=dict(x=[0.0, 1.0], y=[0.0, 1.0]))
    fig.layout.annotations = ()
    fig.update_traces(marker_showscale=False, selector=dict(mode="markers"))
    fig.update_traces(textfont_size=10, selector=dict(mode="markers+text"))
    fig.update_traces(textfont_size=10, selector=dict(mode="text"))
    with ui.figure_panel("m-map", "Where can the aurora be seen?"):
        st.plotly_chart(fig, width="stretch", config={**ui.PLOT_CONFIG, "staticPlot": True}, theme=None, key="chart-m-map")
        st.html('<p class="ss-fig__take"><b>Green</b> is the chance of seeing the aurora, the thick line how far '
                'south it may reach. <b>Grey</b> is daylight.</p>')

    ui.h2("What it means")
    g, _ = theme.g_class(kp)
    ui.steps([("Now", "Level", ui.esc(aurora.impacts_text(kp))),
              ("Aurora", "Hamburg and Berlin", "Chance" + f' {cities.loc["Hamburg", "chance (%)"]:.0f}% and '
               f'{cities.loc["Berlin", "chance (%)"]:.0f}%. A dark, clear sky is needed.'),
              ("Warning", "About one hour", "The solar wind is measured 1.5 million km ahead of Earth.")])
    st.link_button("Open the full site", "/?view=desktop", width="stretch")
    ui.footer("Solar wind: NOAA SWPC. Kp nowcast: GFZ Potsdam.")


page()
