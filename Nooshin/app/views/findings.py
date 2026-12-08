"""Key findings of the final comparison, each with its figure."""
import pandas as pd
import streamlit as st

from core import assets, findings, ui

ui.page_header("Key findings",
               "Every number on this page comes from the final comparison on the held-out test years 2021–2025 "
               "(14,606 forecasts) and the holdout year 2026. The evaluation protocol was written and fingerprinted "
               "before any test score was computed. Intervals: paired moving-block bootstrap, 95%.")

scores = assets.finding("scores_test_2021_2025_ci95")
paper = assets.finding("paper_table_test_and_holdout").set_index("forecast")
events = assets.finding("storm_event_summary").rename(columns={"Unnamed: 0": "forecast"}).set_index("forecast")
swpc = assets.finding("swpc_comparison")
swpc_test = swpc[swpc["period"] == "test 2021-2025"].set_index("forecast")


def value(forecast, metric):
    return float(scores[(scores["forecast"] == forecast) & (scores["metric"] == metric)]["value"].iloc[0])


best, tree, pers = "GRU, seed ensemble", "LightGBM", "Persistence"
kpis = [(f"{value(best, 'RMSE of Kp, all forecasts'):.3f}", "RMSE of Kp, GRU seed ensemble (best of 13 forecasts)"),
        (f"{value(tree, 'RMSE of Kp, all forecasts'):.3f}", "RMSE of Kp, LightGBM"),
        (f"{value(pers, 'RMSE of Kp, all forecasts'):.3f}", "RMSE of Kp, persistence (last completed block)"),
        (f"{float(paper.loc[best, 'RMSE of Kp (holdout 2026)']):.3f}", "RMSE in the unseen year 2026"),
        (f"{events.loc[best, 'events detected']:.0%}", "of the storm events detected (Kp ≥ 5−)"),
        (f"{swpc_test.loc[best, 'HSS']:.2f} vs {swpc_test.loc['NOAA SWPC 3-day forecast', 'HSS']:.2f}",
         "storm warning skill (HSS): ours against NOAA SWPC")]
for col, (v, label) in zip(st.columns(len(kpis)), kpis):
    col.html(f'<div class="ss-kpi"><div class="v">{v}</div><div class="l">{label}</div></div>')

ui.section("1 · The pre-registered hypotheses",
           "Each row is one hypothesis fixed before the test years were scored, on its own scale; the green side "
           "is better for the first forecast.")
ui.show(findings.hypotheses(assets.finding("primary_hypotheses")), key="findings_hypotheses")
st.markdown("The GRU seed ensemble is significantly better than LightGBM in RMSE (H1) but not in warning skill (H2), "
            "far better than persistence (H3), and the general-purpose TabPFN-2 does not reach LightGBM (H4).")

ui.section("2 · Against the official NOAA SWPC forecast", "On the common blocks of 2022–2025, by SWPC lead time.")
lead = assets.finding("swpc_by_lead_time")
ui.show(findings.swpc_by_lead(lead, "RMSE"), key="findings_swpc_rmse")
ui.show(findings.swpc_by_lead(lead, "HSS"), key="findings_swpc_hss")
st.markdown("Our forecast has about half the RMSE of SWPC and more than twice its warning skill at every SWPC lead "
            "time. The lead times differ: SWPC is a 3-day forecast made by forecasters, ours a 1-hour forecast from "
            "the solar wind at L1, so the comparison shows the value of real-time solar wind.")

ui.section("3 · Where the errors are")
ui.show(findings.rmse_by_level(assets.finding("rmse_by_kp_level")), key="findings_rmse_level")
ui.show(findings.coverage_by_level(assets.finding("coverage_by_kp_level")), key="findings_coverage_fig")
ui.show(findings.rmse_by_year(assets.finding("rmse_by_year")), key="findings_years_fig")
st.markdown("Errors grow with storm strength, and the 80% interval becomes too narrow in storms; the ranking of the "
            "forecasts holds in every year, including the unseen year 2026.")

ui.section("4 · Operational checks")
ui.show(findings.nowcast_cost_3d(ui.nowcast_bootstrap(),
                                 assets.finding("nowcast_operational_changes").set_index(["forecast", "metric"])),
        key="findings_nowcast")
st.markdown("Using the real-time GFZ nowcast instead of the final Kp as input costs nothing measurable for LightGBM: "
            "every interval straddles zero. Only persistence, which uses nothing but the last Kp, loses.")
ui.show(findings.hp30_sankey(ui.hp30_events()), key="findings_hp30")
st.markdown("A warning from the half-hourly Hp30 index at the same warning budget moves some storm onsets to an "
            "earlier warning and others to a later one; the net gain is not significant on 293 events.")

ui.section("Downloads")
for name, label in [("scores_test_2021_2025_ci95", "Scores with 95% intervals"),
                    ("primary_hypotheses", "Pre-registered hypotheses"),
                    ("swpc_by_lead_time", "Comparison with NOAA SWPC by lead time"),
                    ("rmse_by_kp_level", "RMSE by Kp level"), ("coverage_by_kp_level", "Coverage by Kp level"),
                    ("rmse_by_year", "RMSE by year"), ("paper_table_test_and_holdout", "Paper table, test and holdout")]:
    ui.download_table(assets.finding(name), f"{label} (CSV)", f"solarsentinel_{name}.csv", f"dl_{name}")
