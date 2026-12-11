"""Method: how was it built?"""
import streamlit as st

from core import assets, findings
from core import ui as core_ui
from kit import ui

SOURCES = ("Evaluation: held-out test years 2021–2025 (14,606 forecasts) and holdout 2026, protocol fixed before "
           "scoring. Data: NASA OMNI, GFZ Potsdam (doi:10.5880/Kp.0001), NOAA SWPC. Models and evaluation: Nooshin; "
           "real-time data pipeline: Alex.")
BEST, TREE, PERS = "GRU, seed ensemble", "LightGBM", "Persistence"

scores = assets.finding("scores_test_2021_2025_ci95")
rmse = scores[scores["metric"] == "RMSE of Kp, all forecasts"].set_index("forecast")["value"]
gain = 1 - rmse[BEST] / rmse[PERS]

ui.hero("Behind it", "How was it built?",
        f"Six steps, from 31 years of measurements to a live forecast. The best of 10 models and 3 baselines makes {gain:.0%} "
        f"smaller errors than simply repeating the last Kp, on five years it never saw. Kp is the 0 to 9 index of "
        f"how much Earth's magnetic field is disturbed.", number="Method")

ui.steps([
    ("1", "Data", "Minute-by-minute solar wind from NASA OMNI and the official Kp index from GFZ Potsdam. "
                  "<b>31 years</b> (1995–2026)."),
    ("2", "Cleaning and gaps", "Short gaps are filled with the last measured value, only from minutes before the forecast is issued, "
                               "and every filled minute is marked, so the models know. "
                               "A forecast needs <b>144 of 180</b> minutes."),
    ("3", "Targets and baselines", "The target is the Kp of the next 3-hour block. Bars to beat: persistence, "
                                   f"climatology, a physical formula. Persistence error: <b>{rmse[PERS]:.2f} Kp</b>."),
    ("4", "10 models, 3 baselines", "Tree models, neural networks for sequences and two foundation models, all on the "
                                f"same blocks. Best error: <b>{rmse[BEST]:.2f} Kp</b>."),
    ("5", "Pre-registered test", "Hypotheses and metrics were written down and fingerprinted before any test score "
                                 "existed. <b>14,606</b> forecasts, scored once."),
    ("6", "Live app", "The best model runs on real-time NOAA data and refreshes its forecast "
                      "<b>every 5 minutes</b>."),
], now=5)

ui.h2("Why a seed ensemble of GRUs?")
ui.steps([
    ("GRU", "A network for sequences", "A GRU reads the last 180 minutes of solar wind in order, so it can pick up "
                                       "a field turning south. It had the lowest error of all 13 forecasts."),
    ("Seeds", "Three networks, one answer", "Each network starts from different random numbers and learns slightly "
                                            "different things. Their mean is steadier than any single one; their "
                                            "spread shows doubt."),
    ("LightGBM", "The second opinion", "A tree model on 68 hand-made physical features. The pre-registered GRU (mean of 3 "
                                       "seeds) beats it in error (H1) but not significantly in warning skill (H2). The "
                                       "app runs the retrained seed ensemble of the same design; both are in the ranking."),
])

ui.h2("How the uncertainty is made")
ui.steps([
    ("1", "Quantiles", "The networks also learn the 10 %, 50 % and 90 % levels, not only one Kp."),
    ("2", "Conformal 80 % interval", "The quantile range is stretched on the 2016–2020 validation years until "
                                     "it contained the true Kp in 80 % of cases."),
    ("3", "Warning rule", "A storm warning is issued when the forecast crosses a threshold chosen on the same "
                          "validation years, aimed at the storm line Kp 5−."),
])

hyp = assets.finding("primary_hypotheses")
ui.figure("method-hyp", "The pre-registered hypotheses",
          findings.hypotheses(hyp),
          "H1 and H3 are clear wins (GRU against LightGBM and against persistence in error); H2 is a tie in warning "
          f"skill and H4 shows TabPFN-2 does not reach LightGBM. The best error is {rmse[BEST]:.2f} Kp against "
          f"{rmse[TREE]:.2f} for LightGBM and {rmse[PERS]:.2f} for persistence.",
          "Final comparison on test years 2021–2025, paired moving-block bootstrap, 95 % intervals. "
          "Each row is on its own scale.")

ui.note("the forecast sees the solar wind only once it passes L1 (1.5 million km towards the Sun), so the warning "
        "time is about one hour. Peaks of the strongest storms come out too low and the interval is too narrow "
        "in storms. Live data are real-time quality, shifted to Earth with a simple flat-front model.", limit=True)

with st.expander("Go deeper: what is in the data and how was it split?"):
    st.markdown(
        "- **Solar wind:** NASA OMNI 1-minute data 1995–2026, shifted to Earth's bow shock; NOAA SWPC real-time "
        "solar wind for the live forecast.\n"
        "- **Kp:** GFZ Potsdam, final values for training and scoring, the nowcast for live inputs.\n"
        "- **Split in time:** training 1995–2015, validation 2016–2020 for every choice, test 2021–2025 used once, "
        "2026 as an unseen holdout: RMSE 0.75, 81% of observed Kp inside the 80% interval.")
    core_ui.download_table(hyp, "Pre-registered hypotheses (CSV)", "solarsentinel_primary_hypotheses.csv",
                           "dl_method_hyp")
    st.page_link("modules/trust.py", label="How good was it in practice? The track record →")
ui.footer(SOURCES)
