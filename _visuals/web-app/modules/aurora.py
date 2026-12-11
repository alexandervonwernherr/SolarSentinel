"""Aurora map: where could the aurora be seen during the forecast block?"""
import pandas as pd
import streamlit as st

from core import aurora
from kit import data, ui

SOURCES = ("Forecast: Solar Sentinel GRU seed ensemble on NOAA SWPC real-time solar wind. Geomagnetic latitude: "
           "World Magnetic Model 2025 (NOAA NCEI). Aurora limits: NOAA SWPC space weather scales.")


@st.fragment(run_every="5min")
def page():
    fc, note = data.current()
    if fc is None:
        ui.hero("Forecast", "Can I see the aurora tonight, and where?",
                "The live data cannot be read right now, so there is no aurora outlook at this moment.")
        st.html(f'<p class="ss-note is-limit"><b>Why:</b> {ui.esc(note)} The other pages work without live data: '
                'try the storm replay or the track record.</p>')
        st.page_link("modules/replay.py", label="Watch the forecast through the May 2024 storm →")
        st.page_link("modules/trust.py", label="See how good the forecast was in 2021–2025 →")
        return

    kp, lo, hi, start, end = fc["kp"], fc["lo"], fc["hi"], fc["start"], fc["end"]
    q = fc["quantiles"]
    middle = start + pd.Timedelta(minutes=90)
    cities = aurora.city_table(kp, lo, hi, q, middle)
    pick = cities.set_index("city")
    limit = float(aurora.boundary_latitude(kp))
    hh, be = pick.loc["Hamburg"], pick.loc["Berlin"]
    where = f"The aurora may reach down to {limit:.0f}° geomagnetic latitude"
    lede = (f"{where}. Forecast for {start:%H:%M}–{end:%H:%M} UTC, Kp {ui.kp_text(kp)}. "
            f"Chance in Hamburg {hh['chance (%)']:.0f}%, in Berlin {be['chance (%)']:.0f}%.")
    ui.hero("Forecast", "Can I see the aurora tonight, and where?", lede, number="Aurora map")
    if note:
        st.html(f'<p class="ss-note is-limit"><b>Note:</b> {ui.esc(note)}</p>')

    # a region switch on the navy page (not inside the light card), so the theme's own contrast applies
    view = st.radio("Centre the globe on", list(aurora.VIEWS), horizontal=True, key="aurora-view",
                    help="The globe can also be turned by dragging it with the mouse.")
    box = ui.figure_panel("aurora-map", f"Where the aurora may be seen ({view})")
    with box:
        ui.chart(ui.aurora_layout(aurora.aurora_map(kp, lo, hi, q, middle, view), height=720), "aurora-map")
        st.html(f'<p class="ss-fig__take"><b>Takeaway:</b> The thick line is how far south the aurora may reach at '
                f'{limit:.0f}° geomagnetic latitude; the dashed lines are the likely range (Kp {ui.kp_text(lo)} to '
                f'{ui.kp_text(hi)}). Green is the chance of seeing it, grey is daylight.</p>'
                '<p class="ss-fig__source">Drag the globe to turn it. Map for the middle of the block. Forecast: Solar Sentinel; '
                'limits: NOAA SWPC G scale.</p>')

    ui.figure("outlook", "Which Kp does each city need?",
              aurora.city_outlook(kp, lo, hi, q),
              f"A city sees the aurora if the forecast reaches its dot. Hamburg needs Kp {ui.kp_text(hh['Kp needed'])}, "
              f"Berlin Kp {ui.kp_text(be['Kp needed'])}; the forecast is {ui.kp_text(kp)}.",
              "Kp needed from the geomagnetic latitude of each city; forecast and 80% interval from Solar Sentinel.")

    with st.expander("Go deeper: what are the numbers for every city?"):
        shown = cities.rename(columns={"sun elevation": "sun elevation (°)"}).round(1)
        st.dataframe(shown, hide_index=True, key="aurora-cities")
        st.caption("Chance = probability that the Kp that actually happens reaches the Kp the city needs. "
                   "Dark sky = the sun is at least 12° below the horizon at the middle of the block.")

    ui.note("the limit is approximate. It describes an aurora low on the northern horizon, in a dark and clear "
            "sky, near local midnight. Clouds and city lights are not in the forecast.", limit=True)
    ui.home_link()
    ui.footer(SOURCES)


page()
