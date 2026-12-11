"""Why this forecast: which part of the solar wind pushed the forecast up or down?"""
import streamlit as st

from core import charts, explain
from kit import data, ui

SOURCES = ("Explanation: Shapley values (Shapley 1953) of the Solar Sentinel GRU ensemble. Solar wind: NOAA SWPC "
           "real-time solar wind (L1).")


@st.fragment(run_every="5min")
def page():
    fc, note = data.current()
    title = "What drives this forecast right now?"
    if fc is None:
        ui.hero("Forecast", title, "The live data cannot be read right now, so there is nothing to explain at this moment.")
        st.html(f'<p class="ss-note is-limit"><b>Why:</b> {ui.esc(note)} The other pages work without live data.</p>')
        st.page_link("modules/lab.py", label="Try the what-if lab instead →")
        return

    w, start = fc["window"], fc["start"]
    shares, occlusion = data.explanation(w["raw"][0], w["filled"][0], w["last_kp"], start)
    words = "; ".join(explain.summary(shares))
    ui.hero("Forecast", title, f"{words.capitalize() if words else 'No single input moved the forecast much'}. "
            f"Forecast Kp {ui.kp_text(fc['kp'])} for {start:%H:%M}–{fc['end']:%H:%M} UTC.", number="Why this forecast")
    ui.guide("search", "The model looked at the last 180 minutes of solar wind, split into seven groups of inputs, "
                       "and measured how much each group moved the forecast.")
    if note:
        st.html(f'<p class="ss-note is-limit"><b>Note:</b> {ui.esc(note)}</p>')

    box = ui.figure_panel("waterfall", "Which inputs pushed the forecast up or down?")
    with box:
        ui.chart(explain.waterfall(shares), "why-waterfall")
        st.html(f'<p class="ss-fig__take"><b>Takeaway:</b> {ui.esc(words) or "no group moved the forecast by 0.01 or more"}. '
                'Bars to the right raise Kp, bars to the left lower it.</p>'
                '<p class="ss-fig__source">Shapley values over all 128 combinations of the seven input groups; a '
                'switched-off group is set to its training mean.</p>')

    ui.figure("heatmap", "Which minutes mattered?", explain.time_heatmap(occlusion),
              f"The stronger the colour, the more that stretch of the 180 minutes changed the forecast of Kp {fc['kp']:.2f}.",
              "Occlusion in time: each stretch of solar wind is hidden in turn. Solar Sentinel.")

    ui.h2("The solar wind the forecast read")
    sw = data.solar_wind_24h(fc)
    figs = charts.solar_wind_figures(sw, shade=[data.input_window(fc)], now=fc["now"], height=220)
    win = sw[(sw["time_utc"] >= data.input_window(fc)[0]) & (sw["time_utc"] <= data.input_window(fc)[1])]
    bz, speed, dens = win["bz_gsm"].min(), win["speed"].mean(), win["density"].mean()
    box = ui.figure_panel("sw", "Magnetic field, speed and density")
    with box:
        for name in ("field", "speed", "density"):
            ui.chart(figs[name], f"why-sw-{name}")
        st.html(f'<p class="ss-fig__take"><b>Takeaway:</b> In the window Bz fell to {bz:.1f} nT, the speed averaged '
                f'{speed:.0f} km/s and the density {dens:.1f} particles per cm³. Shaded: the 180 minutes the '
                'forecast reads.</p><p class="ss-fig__source">NOAA SWPC real-time solar wind at L1, shifted to Earth.</p>')
    ui.steps([
        ("Bz", "The direction of the magnetic field", "Bz is the north-south part of the magnetic field the solar wind "
               "carries. Below 0 it points south and opens Earth's field: the strongest driver of storms."),
        ("Speed", "How fast the wind blows", "Typical is 300 to 500 km/s. Above 600 km/s the wind hits Earth hard."),
        ("Density", "How crowded the wind is", "Particles per cm³. Dense wind adds push, but matters less than Bz."),
    ])

    with st.expander("Go deeper: what are L1 and the seven input groups?"):
        st.markdown("L1 is a point 1.5 million km from Earth towards the Sun where a satellite measures the solar "
                    "wind about an hour before it reaches us. The model also reads the last Kp that was measured, so "
                    "that group counts as an input too.")
    ui.note("the explanation shows what the model uses, not what the Sun physically does. A group that moves the "
            "forecast is a clue, not proof of cause.", limit=True)
    ui.home_link()
    ui.footer(SOURCES)


page()
