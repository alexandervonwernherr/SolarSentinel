"""Team (reserve page, url /team, not in the menu): who built Solar Sentinel and why."""
import streamlit as st

from kit import ui

ui.hero("Behind it", "Who built Solar Sentinel?",
        "Three people from a data science bootcamp. Each part of the project has one "
        "name behind it.", number="Team")

st_img = ui.image_uri("guide/team_sentinels.jpg")
ui.h2("The team")
st.html(f'<img src="{st_img}" alt="The three Sentinels: Karl, Nooshin and Alex" '
        'style="width:100%;border-radius:16px;display:block">')

ui.steps([
    ("Karl Batke", "Dashboard, mobile view and storyline", "Built this app: the pages, the phone view and the "
                                                            "story from the Sun to the forecast."),
    ("Nooshin", "Models, evaluation and the original web app", "Trained and compared the 13 models, "
                                                                          "ran the pre-registered test, built the "
                                                                          "first web app."),
    ("Alex", "Real-time data pipeline", "Fetches the live solar wind and Kp, shifts it to Earth and "
                                                    "feeds the forecast every 5 minutes."),
])

ui.h2("Why we did it")
st.markdown(
    "Geomagnetic storms can disturb power grids, satellites and navigation, and the warning time is short: about "
    "one hour. We wanted a forecast that uses the solar wind measured just before, and that says honestly how "
    "sure it is. We tested it fairly against simple baselines and the official NOAA forecast, and we built this "
    "app so that anyone can replay past storms and try their own.")

st.page_link("modules/method.py", label="How it was built →")
ui.footer("Team photo and guide figures: project artwork. Data: NASA OMNI, GFZ Potsdam, NOAA SWPC.")
