"""Evaluation: verification diagrams of all forecasts on the held-out test years 2021-2025."""
import numpy as np
import pandas as pd
import streamlit as st

from core import assets, charts, ui, verification

ui.page_header("Evaluation of the forecasts",
               "Every diagram is computed from the 14,606 forecasts of the test years 2021–2025, which none of the "
               "models saw in training or tuning. Choose the forecasts to compare; the GRU seed ensemble is always blue "
               "and LightGBM always orange, the others in grey.")

data = verification.subset(ui.evaluation(), "test_2021_2025")
keys = ui.forecast_keys()
names = list(keys)
chosen = ui.choose_forecasts(names, "evaluation_forecasts")


@st.cache_data(show_spinner="Computing the verification diagrams...")
def diagrams():
    thresholds_kp, murphy = verification.murphy_kp(data, keys)
    thresholds_p, murphy_p = verification.murphy_probability(data, keys)
    curves, decomposition = verification.corp(data, keys)
    return {"thresholds_kp": thresholds_kp, "murphy": murphy, "thresholds_p": thresholds_p, "murphy_p": murphy_p,
            "taylor": verification.taylor_statistics(data, keys), "curves": curves, "decomposition": decomposition,
            "warnings": verification.warning_scores(data, keys)}


d = diagrams()
scores = assets.finding("scores_test_2021_2025_ci95")

ui.section("Ranking with 95% intervals", "Paired moving-block bootstrap of the final comparison (lower is better).")
metric = st.selectbox("Score", ["RMSE of Kp, all forecasts", "RMSE of Kp, storm targets", "MAE of Kp", "Brier score",
                                "Pinball loss (10/50/90%)", "Mean interval score (80%)"], key="evaluation_metric")
ui.show(charts.ranking(scores, metric), key="evaluation_ranking")

ui.section("Murphy diagrams", "Mean elementary score for every threshold θ (Ehm et al. 2016): a forecast that is "
                              "lower at every θ is better for every user, whatever their threshold. The area under a "
                              "curve is half the mean squared error.")
ui.show(verification.murphy_figure(d["thresholds_kp"], d["murphy"], chosen, "Murphy diagram of Kp, test 2021–2025",
                                   "threshold θ (Kp)", storm_line=True), key="evaluation_murphy")
reference = st.selectbox("Difference to", names, index=names.index("LightGBM"), key="evaluation_murphy_reference")
ui.show(verification.murphy_figure(d["thresholds_kp"], d["murphy"], [*chosen, reference],
                                   f"Murphy diagram of Kp, difference to {reference}", "threshold θ (Kp)",
                                   relative_to=reference, storm_line=True), key="evaluation_murphy_relative")
ui.show(verification.murphy_figure(d["thresholds_p"], d["murphy_p"], chosen,
                                   "Murphy diagram of the storm probability, test 2021–2025",
                                   "threshold θ (probability)", log_x=True), key="evaluation_murphy_probability")

ui.section("Taylor diagram", "Correlation, standard deviation and centred RMS difference of Kp in one picture "
                             "(Taylor 2001); the observation sits on the x-axis at 1.")
ui.show(verification.taylor_figure(d["taylor"], chosen), key="evaluation_taylor")

ui.section("Calibration of the storm probability", "CORP reliability diagram with the PAV algorithm (Dimitriadis, "
                                                   "Gneiting & Jordan 2021); Brier score = MCB − DSC + UNC.")
with_probability = [n for n in names if n in d["curves"]]
one = st.selectbox("Forecast", with_probability, index=with_probability.index("GRU, seed ensemble"),
                   key="evaluation_reliability")
colour = verification.colours(names, [one])[one]
ui.show(verification.reliability_figure(d["curves"], d["decomposition"], one, colour), key="evaluation_reliability_fig")
ui.show(verification.probability_histogram(d["curves"], one, colour), key="evaluation_histogram")
ui.show(verification.mcb_dsc_figure(d["decomposition"], chosen), key="evaluation_mcb_dsc")

ui.section("Storm warnings", "Performance diagram (Roebber 2009): probability of detection against success ratio, "
                             "with lines of equal critical success index and equal bias.")
ui.show(verification.performance_figure(d["warnings"], chosen), key="evaluation_performance")

ui.section("Downloads")
ui.download_table(scores, "Scores with 95% intervals (CSV)", "solarsentinel_scores_test_2021_2025.csv", "dl_scores")
ui.download_table(d["decomposition"], "Brier score decomposition MCB, DSC, UNC (CSV)",
                  "solarsentinel_brier_decomposition.csv", "dl_decomposition")
ui.download_table(d["warnings"], "Warning scores POD, FAR, CSI, HSS (CSV)", "solarsentinel_warning_scores.csv",
                  "dl_warnings")
ui.download_table(pd.DataFrame({"threshold": d["thresholds_kp"], **d["murphy"]}), "Murphy diagram of Kp (CSV)",
                  "solarsentinel_murphy_kp.csv", "dl_murphy")
