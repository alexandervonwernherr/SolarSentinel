"""SolarSentinel: forecasting geomagnetic storms from the solar wind.

Run locally from the project folder:  streamlit run Nooshin/app/streamlit_app.py
"""
import sys
from pathlib import Path

import streamlit as st

APP_DIR = Path(__file__).resolve().parent
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

st.set_page_config(page_title="SolarSentinel · geomagnetic storm forecast", page_icon="☀️", layout="wide",
                   initial_sidebar_state="collapsed")

from core import assets, theme  # noqa: E402

st.html(theme.CSS)
try:
    manifest = assets.verify_manifest()
except RuntimeError as error:
    st.error(f"The app's data files could not be verified, so nothing is shown. {error}")
    st.stop()

pages = [
    st.Page(APP_DIR / "views" / "live.py", title="Live forecast", icon=":material/satellite_alt:", default=True),
    st.Page(APP_DIR / "views" / "whatif.py", title="What-if lab", icon=":material/tune:"),
    st.Page(APP_DIR / "views" / "replay.py", title="Storm replay", icon=":material/history:"),
    st.Page(APP_DIR / "views" / "evaluation.py", title="Evaluation", icon=":material/analytics:"),
    st.Page(APP_DIR / "views" / "storms.py", title="Storms", icon=":material/thunderstorm:"),
    st.Page(APP_DIR / "views" / "findings.py", title="Key findings", icon=":material/insights:"),
    st.Page(APP_DIR / "views" / "team.py", title="Team & goals", icon=":material/groups:"),
    st.Page(APP_DIR / "views" / "method.py", title="Method & data", icon=":material/menu_book:"),
]
navigation = st.navigation(pages, position="top")

with st.sidebar:
    st.html(theme.logo_img(96))
    st.markdown("### SolarSentinel")
    st.caption("Forecasting geomagnetic storms one hour ahead from the solar wind measured at L1.")
    st.caption(f"{len(manifest['files'])} model and data files verified by SHA-256 checksum.")
    st.caption("Research prototype, not an official space weather forecast. For official forecasts see "
               "[NOAA SWPC](https://www.swpc.noaa.gov) and [GFZ](https://kp.gfz.de).")

navigation.run()
