"""Team & goals: why geomagnetic storms matter, what the project set out to do, what was done and who did it."""
import streamlit as st

from core import assets, theme, ui

ui.page_header("Team & goals",
               "SolarSentinel forecasts geomagnetic storms about one hour ahead from the solar wind measured between "
               "the Sun and the Earth. This page explains why that matters, what we set out to do, how we did it and "
               "who we are.")

scores = assets.finding("scores_test_2021_2025_ci95")
rmse = scores[scores["metric"] == "RMSE of Kp, all forecasts"].set_index("forecast")["value"]
events = assets.finding("storm_event_summary").rename(columns={"Unnamed: 0": "forecast"}).set_index("forecast")
swpc = assets.finding("swpc_comparison")
swpc_test = swpc[swpc["period"] == "test 2021-2025"].set_index("forecast")
holdout = assets.finding("paper_table_test_and_holdout").set_index("forecast")
best = "GRU, seed ensemble"

# -- Why it matters ---------------------------------------------------------------------------------------------
ui.section("Why geomagnetic storms matter",
           "When a burst of solar wind with a southward magnetic field hits the Earth, it shakes the Earth's magnetic "
           "field. Modern infrastructure feels it.")
st.html(theme.cards([
    ("⚡", "Power grids", "Storms induce currents in long power lines. They can trip protection, heat transformers and, "
                          "in extreme storms such as March 1989 in Québec, black out a whole region.", theme.SUN_DEEP),
    ("🛰️", "Satellites", "The upper atmosphere heats up and slows satellites down; electronics charge up. In February "
                         "2022, 38 new Starlink satellites were lost to a moderate storm.", theme.AURORA_VIOLET),
    ("📡", "Navigation and radio", "GNSS positioning, precision farming, surveying and high-frequency radio used by "
                                  "aviation become unreliable for hours.", theme.AURORA_TEAL),
    ("🌌", "Aurora", "The same storms paint the sky: in May 2024, aurora was seen as far south as Germany, Italy and "
                    "even Mexico.", theme.AURORA_GREEN),
]))

# -- Goals ------------------------------------------------------------------------------------------------------
ui.section("Our goals")
st.html(theme.cards([
    ("🎯", "Forecast the next three hours", "Predict the Kp index of the next 3-hour block from the solar wind "
                                           "measured right now at the L1 point, 1.5 million km towards the Sun.",
     theme.NAVY_LIGHT),
    ("📏", "Be honest about uncertainty", "Give every forecast an 80% interval, a storm probability and a clear "
                                         "storm warning rule, and check that they hold in practice.", theme.SUN),
    ("🧪", "Test fairly", "Fix the evaluation before looking at the test years, compare 13 forecasts on the same "
                         "blocks and measure ourselves against the official NOAA forecast.", theme.AURORA_VIOLET),
    ("💡", "Explain and share", "Show why a forecast is high or low, let everyone replay past storms and try their "
                               "own scenarios, and keep the forecast running live.", theme.AURORA_GREEN),
]))

# -- What we did ------------------------------------------------------------------------------------------------
ui.section("What we did", "From 31 years of raw measurements to a live forecast, in six steps.")
steps = [
    ("Data", "1-minute solar wind (NASA OMNI) and the official Kp index (GFZ Potsdam), 1995–2026.", theme.SUN),
    ("Cleaning", "Gaps and spikes found; short gaps filled and every filled minute marked, so the models know.",
     theme.SUN_DEEP),
    ("Targets and baselines", "Kp of the next block as target; persistence, climatology and a physical coupling "
                              "formula as the bars to beat.", "#e2557b"),
    ("Models", "Tree models, neural networks for sequences and two foundation models: 13 forecasts in all.",
     theme.AURORA_VIOLET),
    ("Final test", "One pre-registered comparison on the unseen years 2021–2025, then the year 2026 as a last check.",
     theme.AURORA_TEAL),
    ("Live web app", "The best model runs every 5 minutes on real-time data, with explanations and storm replays.",
     theme.AURORA_GREEN),
]
st.html('<div class="ss-steps">' + "".join(
    f'<div class="ss-step" style="--accent:{colour}"><div class="n">{i}</div><h4>{title}</h4><p>{text}</p></div>'
    for i, (title, text, colour) in enumerate(steps, 1)) + "</div>")

# -- Key results ------------------------------------------------------------------------------------------------
ui.section("What came out", "Measured on 14,606 forecasts of the test years 2021–2025 that no model had seen.")
results = [
    (f"{rmse[best]:.2f}", "Typical error of our best forecast in Kp units (RMSE), against "
                          f"{rmse['Persistence']:.2f} for simply repeating the last value.", theme.NAVY_LIGHT),
    (f"{1 - rmse[best] / rmse['Persistence']:.0%}", "smaller error than persistence, the usual bar to beat.",
     theme.SUN_DEEP),
    (f"{events.loc[best, 'events detected']:.0%}", "of all storm events (Kp ≥ 5−) received a warning.",
     theme.AURORA_VIOLET),
    (f"{swpc_test.loc[best, 'HSS']:.2f} vs {swpc_test.loc['NOAA SWPC 3-day forecast', 'HSS']:.2f}",
     "storm warning skill (Heidke skill score) of our forecast against the official NOAA forecast.",
     theme.AURORA_TEAL),
    (f"{float(holdout.loc[best, 'RMSE of Kp (holdout 2026)']):.2f}", "error in the year 2026, which was kept aside "
                                                                     "until the very end.", theme.AURORA_GREEN),
]
st.html('<div class="ss-cards">' + "".join(
    f'<div class="ss-card" style="--accent:{colour}"><div class="big">{value}</div><p>{text}</p></div>'
    for value, text, colour in results) + "</div>")

# -- Team -------------------------------------------------------------------------------------------------------
ui.section("The team", "Built together in the Data Science bootcamp of neue fische, 2026.")
people = [("NH", "Nooshin Hadidian M.", theme.SUN_DEEP, theme.SUN),
          ("AW", "Alexander Werner", theme.NAVY_LIGHT, theme.AURORA_TEAL),
          ("KB", "Karl Batke", theme.AURORA_VIOLET, theme.AURORA_GREEN)]
st.html('<div class="ss-cards">' + "".join(
    f'<div class="ss-card ss-person" style="--accent:linear-gradient(135deg,{a},{b});--ring:{b}">'
    f'<div class="avatar">{initials}</div><h4>{name}</h4><p>SolarSentinel team</p></div>'
    for initials, name, a, b in people) + "</div>")
st.link_button("Code of the project on GitHub", "https://github.com/alexandervonwernherr/SolarSentinel",
               icon=":material/code:")

# -- Explore ----------------------------------------------------------------------------------------------------
ui.section("Explore the site")
a, b, c = st.columns(3)
a.page_link("views/live.py", label="Live forecast: the next three hours", icon=":material/satellite_alt:")
b.page_link("views/whatif.py", label="What-if lab: design your own solar wind", icon=":material/tune:")
c.page_link("views/replay.py", label="Storm replay: watch past storms unfold", icon=":material/history:")
a.page_link("views/evaluation.py", label="Evaluation: every forecast compared", icon=":material/analytics:")
b.page_link("views/findings.py", label="Key findings", icon=":material/insights:")
c.page_link("views/method.py", label="Method & data", icon=":material/menu_book:")
