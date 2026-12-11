"""Solar Sentinel: forecasting geomagnetic storms from the solar wind.

Run locally from this folder:  streamlit run streamlit_app.py
"""
import sys
from pathlib import Path

import streamlit as st

APP_DIR = Path(__file__).resolve().parent
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))

st.set_page_config(page_title="Solar Sentinel · geomagnetic storm forecast", page_icon="☀️", layout="wide")

from core import assets  # noqa: E402
from kit import ui  # noqa: E402

ui.inject_style()
try:
    manifest = assets.verify_manifest()
except RuntimeError as error:
    st.error(f"The app's data files could not be verified, so nothing is shown. {error}")
    st.stop()

M = APP_DIR / "modules"
pages = {
    "Forecast": [
        st.Page(M / "now.py", title="Now", default=True,
                help="Is a geomagnetic storm coming in the next three hours? The live forecast, updated every 5 min."),
        st.Page(M / "aurora.py", title="Aurora map", help="Where the aurora could be seen during the forecast block."),
        st.Page(M / "why.py", title="Why this forecast",
                help="Which parts of the measured solar wind push the current forecast up or down."),
    ],
    "Story": [
        st.Page(M / "story.py", title="Sun to Earth", help="What happens between the Sun and us, in four short clips."),
        st.Page(M / "history.py", title="Storm history", help="Great storms since 1859 and every storm since 2021."),
    ],
    "Evidence": [
        st.Page(M / "trust.py", title="Track record", help="How good the forecast was on five unseen years."),
        st.Page(M / "replay.py", title="Storm replay", help="Watch the forecast through a real storm, block by block."),
        st.Page(M / "lab.py", title="What-if lab", help="Change the solar wind and see when it becomes a storm."),
    ],
    "Behind it": [
        st.Page(M / "method.py", title="Method", help="How the models were built and tested."),
        st.Page(M / "data.py", title="Data", help="Where the data come from and what they cover."),
        st.Page(M / "faq.py", title="FAQ", help="The questions people ask most, and a keyword search for the rest."),
        # reserve page: reachable by URL only, never in the menu
        st.Page(M / "team.py", title="Team", url_path="team", visibility="hidden"),
        # variant B: everything on one scrolling page, linked from the sidebar
        st.Page(M / "onepage.py", title="All on one page", url_path="onepage", visibility="hidden"),
    ],
}

# Phones get one compact page; ?view=desktop or ?view=mobile overrides the guess.
MOBILE_VIEW = True   # deploy switch: False = every visitor gets the full pages
if st.query_params.get("view") in ("mobile", "desktop"):
    st.session_state["view"] = st.query_params["view"]
phone = "Mobi" in st.context.headers.get("User-Agent", "")   # every phone browser puts "Mobi" in its name
if MOBILE_VIEW and st.session_state.get("view", "mobile" if phone else "desktop") == "mobile":
    navigation = st.navigation([st.Page(M / "mobile.py", title="Solar Sentinel")], position="hidden")
else:
    navigation = st.navigation(pages, position="sidebar")
    with st.sidebar:
        st.html('<p class="ss-kicker" style="margin:4px 0 0 12px">Solar Sentinel</p>')
        st.caption("Forecast for the next 3-hour block, issued about one hour before it starts, from the solar wind "
                   "measured at L1.")
        st.page_link(M / "onepage.py", label="Everything on one page", icon=":material/view_day:")

navigation.run()
