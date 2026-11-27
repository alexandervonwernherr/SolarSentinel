# Missing issues – proposals (2026-11-26)

| | |
|---|---|
| **In one sentence** | Work the project needs that has no GitHub issue yet, compared with the 4-week plan (`Nooshin/Solar Sentinel_forcasting_plan.pdf`) and today's data findings. |
| **Status** | Proposals only. Nothing created on GitHub. |
| **What Karl must do** | Pick the ones the team wants (team call), then create them with title, milestone and labels as given. |

Priority: **P1** = blocks other work or the plan's completion criteria. **P2** = needed for a good result. **P3** = only if time is left.
Titles follow the repo pattern `Area: what is done`. Labels use the new `area: …` labels plus a type label.

## Overview

| ID | Proposed title | Milestone | Labels | Prio |
|---|---|---|---|---|
| A | Decision: forecast target Kp or Hp30 | M0 | area: setup, documentation | P1 |
| B | Data: download definitive Kp from GFZ as training target | M1 | area: data, enhancement | P1 |
| C | Data: convert and clean full OMNI history 1995–2025 | M1 | area: data, enhancement | P1 |
| D | Data: keep spacecraft ID and quality fields in the pipeline | M1 | area: data, enhancement | P2 |
| E | Data: target assignment (issue time → Kp block) with one hand-checked row | M1 | area: data, enhancement | P1 |
| F | Features: shared feature module for training, replay and live | M2 | area: features, enhancement | P1 |
| G | Evaluation: chronological splits and leakage checks | M2 | area: evaluation, bug | P1 |
| H | Model: linear regression and LightGBM on the Kp target | M2 | area: model, enhancement | P1 |
| I | Evaluation: error analysis for storm onset, missed storms and false alarms | M3 | area: evaluation, enhancement | P1 |
| J | Evaluation: choose and freeze the storm alert threshold | M3 | area: evaluation, enhancement | P2 |
| K | Evaluation: compare with NOAA and GFZ forecasts | M3 | area: evaluation, enhancement | P2 |
| L | Live: start logging real-time solar wind and Kp now | M4 | area: live, enhancement | P1 |
| M | Live: propagate DSCOVR data from L1 to the bow shock | M4 | area: live, enhancement | P1 |
| N | Live: compare archive (OMNI/Wind) with operational (DSCOVR) inputs | M4 | area: live, enhancement | P2 |
| O | Live: forecast service with forecast log | M4 | area: live, enhancement | P1 |
| P | Live: deploy dashboard with stale-data handling and replay mode | M4 | area: live, enhancement | P1 |
| Q | Docs: final evaluation report and reproduction guide | M5 | area: presentation, documentation | P1 |
| R | Model: prediction intervals (10 % / 90 % quantiles) | M3 | area: model, enhancement | P3 |
| S | Data: strategy for large gaps (fill or drop) | M1 | area: data, enhancement | P1 |
| T | Research: gap analysis of current studies | M0 | area: setup, documentation | P2 |
| U | Docs: short paper about the project | M5 | area: presentation, documentation | P2 |

S–U and the addition to K come from the team meetings in **KW 48** (Wed 25.11. and Thu 26.11.), see the section at the end.

---

## M0 · Project Setup & Planning

### A · Decision: forecast target Kp or Hp30

- **Why:** Everything downstream (target column, baseline, metrics, live source) depends on it. Karl's proposal ([handover.md](../handover.md), [roadmap_hp30.md](../roadmap_hp30.md)) says Hp30 at t+30 / t+60 min. The plan PDF and ADR-001 say official 3-hour Kp for the block containing t+1 h. Both exist side by side today.
- **Tasks:**
  - Present both options in the team call: target, horizon, storm definition (Kp ≥ 5 vs. Hp30 ≥ 5), data source (GFZ Kp_def vs. GFZ Hp30 archive), what the live dashboard shows.
  - Decide: Kp only, Hp30 only, or Kp main track + Hp30 second track.
  - Write the result into `09_adr/ADR.md` (ADR-001), status "accepted".
- **Done when:** ADR-001 is accepted and every model issue (#1, #5, #6, #11, #14, #15) names the same target.
- **Owner suggestion:** Nooshin decides (science), Karl writes the ADR.

## M1 · Data Pipeline & EDA

### B · Data: download definitive Kp from GFZ as training target

- **Why:** Today `kp` comes from OMNI2: an hourly copy of the 3-hour value, rounded thirds (2+ stored as 23, see #19). The plan (section 3) wants **definitive Kp from GFZ** with the product version recorded. GFZ also publishes preliminary values, so the status must be stored per row.
- **Tasks:**
  - Download `Kp_ap_since_1932.txt` from kp.gfz.de (CC BY 4.0). Columns: interval start (UTC), Kp with true thirds (2.333), ap, definitive flag.
  - Store as `_data/kp_gfz.parquet`, one row per 3-hour block: `block_start`, `block_end`, `kp`, `ap`, `status`.
  - Cross-check against OMNI2 `kp` for May 2024 (Gannon storm) and Oct 2003: max difference must be ≤ 0.04.
  - If Hp30 wins in A: same for `Hp30_ap30_complete_series.txt`.
- **Done when:** a loader returns GFZ Kp blocks, the cross-check is in a notebook cell, and the source and version are in `Karl/features.md`.

### C · Data: convert and clean full OMNI history 1995–2025

- **Why:** The clean pipeline (`Karl/tools/clean_omni.py`, #18) has only run on 4 storm years. The plan wants several years over quiet and active phases. Decision 16 in `issues/README.md` proposes 1995–2025.
- **Tasks:**
  - Download `omni_min1995.asc` … `omni_min2025.asc` (≈ 30 files, ~160 MB each).
  - Run `clean_omni.py` for all years and collect the report in `Karl/_clean/report.md`.
  - Coverage table per year: % valid for `bz_gsm`, `speed`, `density`, and the longest gap. Known so far: 2024 speed is 31 % missing, 1989 AE exists only for March.
  - Mark the years where the IMF spacecraft changes (ACE ↔ Wind, see D).
- **Done when:** 31 clean Parquet files exist and the coverage table shows which years are usable for training.

### D · Data: keep spacecraft ID and quality fields in the pipeline

- **Why:** The plan (section 3) says "retain propagation time shifts, spacecraft identifiers, and available quality information". The pipeline throws them away today. We found: 2022/2024 use only Wind, 1989 only IMP 8, 2003 a mix. Negative time shifts depend on the spacecraft (see `Karl/features.md` section 5).
- **Tasks:** add HRO words 5 (IMF spacecraft), 6 (plasma spacecraft), 7–8 (number of points), 9 (% interpolated), 11 (RMS time shift) to `MCOLS` in `omni_year_to_parquet.py` and `clean_omni.py`, with fill values 99 / 999 / 999999.
- **Done when:** every clean row has `imf_sc`, `sw_sc`, `n_imf`, `n_plasma`, `pct_interp`, and they are in `features.md`.

### E · Data: target assignment (issue time → Kp block) with one hand-checked row

- **Why:** The plan names this the **first milestone**: "a single forecast that can be reconstructed by hand". The rule is subtle: issue time 11:30 → t+1 h = 12:30 → block 12:00–15:00. A time of exactly 15:00 belongs to the block starting at 15:00.
- **Tasks:**
  - Function `target_block(issue_time) -> (block_start, block_end)`.
  - Tests: 10:30 → 09–12, 11:30 → 12–15, 14:00 → 15–18, 23:30 → 00–03 next day (midnight case).
  - Build one training row by hand for 2024-05-10 11:30 UTC: input window 08:30–11:30, last *published* Kp block, target = definitive Kp 12–15. Write it down in a markdown table.
- **Done when:** the tests pass and a colleague can rebuild that row from the doc.

## M2 · Features & Baseline Evaluation

### F · Features: shared feature module for training, replay and live

- **Why:** ADR-008 and plan section 7: "the same feature function should be used in training, replay, and live operation". Today the features live in notebook cells (`b_sum`, `*_slope`), copied three times (`SolarSentinel*.ipynb`).
- **Tasks:**
  - `features.py` with one function `make_features(df, issue_time)` using only data ≤ issue time.
  - Windows 30 min and 3 h: median / min / max / std of speed, density, Bz. Southward minutes, longest southward run (a gap breaks the run), sum of \|Bz south\|, V·Bs, pressure, 10–30 min slope, coverage, age of the last value.
  - NaN rule from ADR-007: skip the window if coverage < 50 % (30 min) or < 70 % (3 h).
  - **Future-information test:** cut all rows after the issue time, recompute, values must be identical.
- **Done when:** the three notebooks import the module, and the future-information test passes.

### G · Evaluation: chronological splits and leakage checks

- **Why:** The findings in `handover.md` show `SolarSentinel.ipynb` cell 7: the test set is used as `eval_set` (early stopping sees the test), `ae_future_mean` / `logae_target` are not dropped (the model sees the future), and cell 8 applies `log1p` twice. The R² 0.89 is therefore not a forecast.
- **Tasks:**
  - Splits by ADR-002: train 1995–2015, validation 2016–2020, test 2021–2025, 6 h gap at each border. All forecasts of one target block stay on one side.
  - Early stopping only on validation. Test is touched once, at M5.
  - Drop all target and running-index columns from X (plan section 6: Kp, ap, SYM-H, AE …).
- **Done when:** one split function is used by every model, and the old R² is documented as "not a forecast".

### H · Model: linear regression and LightGBM on the Kp target

- **Why:** Plan section 8 order: persistence → regularized linear → gradient-boosted trees. The existing LightGBM predicts AE, not Kp.
- **Tasks:** Ridge regression and LightGBM on the features from F and the target from E, with and without "last known Kp" as input (shows how much comes from the solar wind itself). Optional: predict ΔKp and add it to the last Kp.
- **Done when:** both models are in the shared results table (#11) next to persistence and Newell (#1), on the same validation issue times.

## M3 · Advanced Models & Error Analysis

### I · Evaluation: error analysis for storm onset, missed storms and false alarms

- **Why:** Plan sections 9.2 and 10: averages hide the moments that matter. Persistence is hard to beat on average, but bad at storm onset.
- **Tasks:**
  - Split test blocks into quiet, onset (first storm block after quiet), continuation, recovery.
  - Per model: MAE, mean signed error during storms, recall / precision for Kp ≥ 5, missed storm count, false alarm count, warning time (first alert → storm block start).
  - Count independent storm episodes, not minutes.
  - Plot the 10 largest errors over time.
- **Done when:** one table and one plot per model, and #12 (case studies) uses them.

### J · Evaluation: choose and freeze the storm alert threshold

- **Why:** Plan 9.2: start with alert at predicted Kp ≥ 5. A lower threshold may catch more storms at the cost of false alarms. It must be chosen on validation and frozen before the final test. Decision 14 (Kp ≥ 5 vs. ≥ 5−) is also still open.
- **Tasks:** precision/recall curve on validation over thresholds 4.0–5.67. Pick one, write it into the ADR with the date.
- **Done when:** the threshold is in the ADR, marked "frozen".

### K · Evaluation: compare with NOAA and GFZ forecasts

- **Why:** Handover decision 2: the GFZ Hp30 forecast and the NOAA 3-day forecast are the "opponent". The report must say how early each one warned.
- **Tasks:** collect archived NOAA forecasts (`services.swpc.noaa.gov`) and/or GFZ forecasts for the test period. Match by target interval and record issue times. If no archive exists, start saving them daily now (see L).
- **Done when:** a table "our model vs. NOAA vs. GFZ" for matching intervals, with issue times.
- **Added KW 48 (Thu 26.11.):** the team decided that the GFZ forecast is only the opponent, never a model input, and that RMSE is the comparison metric. Done when also needs: a test shows no GFZ forecast value is in X.

### R · Model: prediction intervals (10 % / 90 % quantiles) – P3

- **Why:** Plan section 10, "if time permits". It shows how sure the model is, especially during storms.
- **Tasks:** LightGBM with `objective="quantile"` for α = 0.1 and 0.9. Report coverage (share of true values inside) and mean width, separately for storms.
- **Done when:** coverage is near 80 %, or the deviation is explained.

## M4 · Live Forecasting & Dashboard

### L · Live: start logging real-time solar wind and Kp now

- **Why:** Plan week 1: "begin live logging". A log can't be made later: every day not logged is lost for the archive-vs-live comparison (N) and for the live proof.
- **Tasks:**
  - Small script, every minute: NOAA RTSW JSON (`services.swpc.noaa.gov/products/solar-wind/plasma-1-day.json`, `mag-1-day.json`), NOAA estimated Kp, optional GFZ Hp30 nowcast.
  - Store per row: observation time, **receipt time**, spacecraft (DSCOVR/ACE), values. Append to one Parquet/CSV per day.
  - Run it on a machine that stays on (or a scheduled cloud job).
- **Done when:** the log runs ≥ 7 days without gaps > 10 min, and the gaps are reported.

### M · Live: propagate DSCOVR data from L1 to the bow shock

- **Why:** OMNI timestamps are already shifted to the bow shock (see `Karl/features.md`). Live DSCOVR data are **not** shifted. Without the shift, training and live features mean different times.
- **Tasks:** simple ballistic shift Δt = (X_spacecraft − X_bowshock) / V_x, using the spacecraft position from NOAA. Keep three times per row (plan 5.2): measured, received, estimated arrival. Validate against OMNI `timeshift_s` for an overlap period.
- **Done when:** the median difference to OMNI's time shift is < 5 min on an overlap week.

### N · Live: compare archive (OMNI/Wind) with operational (DSCOVR) inputs

- **Why:** Plan section 10 calls this the most valuable research contribution. Our finding: 2022 and 2024 OMNI IMF data come only from Wind, live data come from DSCOVR, so the model is trained on a different spacecraft than it runs on.
- **Tasks:** for an overlap period, plot both after time alignment. Median difference and spread per variable, quiet vs. storm. Run the same model on both inputs and count how often the alert changes.
- **Done when:** one plot per variable and a table "alert changed in X % of issue times".

### O · Live: forecast service with forecast log

- **Why:** Plan week 3: "a working path from data receipt to forecast and alert". The current dashboard (`Karl/tools/kp_dashboard.py`) only shows NOAA Kp, no own forecast.
- **Tasks:** every minute: load the latest live data (L, M) → `make_features` (F) → model → forecast. Log issue time, latest input time, coverage, spacecraft, model version, prediction, alert, target interval (plan table 5.1 "Live forecast log"). No forecast if coverage is too low, and log the reason.
- **Done when:** the log has ≥ 24 h of forecasts and the withheld forecasts have reasons.

### P · Live: deploy dashboard with stale-data handling and replay mode

- **Why:** A deliverable in the plan (section 11, week 4), but there is no issue for it.
- **Tasks:**
  - Show live solar wind, latest NOAA Kp, our forecast **with its target interval**, the alert, the issue time and the age of the latest input.
  - If the feed stops: keep the last forecast with its timestamp and a clear "stale data" message.
  - Replay mode: play May 2024 minute by minute with the same feature and model code.
  - Choose the hosting (e.g. Streamlit Community Cloud) against the bootcamp rules. Check that the forecast log survives a restart.
- **Done when:** a public URL works, the replay of May 2024 runs, and a feed interruption is demonstrated.

## M5 · Final Deliverables & Presentation

### Q · Docs: final evaluation report and reproduction guide

- **Why:** Plan week 4: "final evaluation table, instructions for reproducing the results, and case studies showing both an informative warning and a failure".
- **Tasks:**
  - Run the frozen model once on the untouched test period (G, J).
  - Final table: all models vs. persistence (MAE, RMSE, recall, precision, warning time), with uncertainty from resampling storm episodes.
  - README section "Reproduce": exact commands from `uv sync` to the final table.
  - One success case and one failure case from #12.
- **Done when:** a teammate on a fresh clone gets the same final table.

---

## New from the team meetings KW 48

Source: meetlens summaries of the meetings Wed 25.11. and Thu 26.11. (checked by Karl before use). Template from #10.

### S · Data: strategy for large gaps (fill or drop)

- **Goal:** One rule for which gaps are filled and when a window is dropped, used by every model and the live app.
- **Tasks:**
  - Gap length distribution per column on the clean data (Karl delivers it from the pipeline, #18).
  - Small gaps: interpolation, as discussed (Thu 26.11.). Check against ADR-007 / ADR-004 rule 4: interpolation must not use future points in live, so use forward-fill or past-only methods there.
  - Large gaps: compare methods from current studies (T).
  - Decide in the team meeting on **Mon 30.11. (KW 49)**.
- **Input → Output:** clean OMNI Parquet (#17, #18) + gap table + T → rule in `09_adr/ADR.md` (ADR-007)
- **Done when:** ADR-007 has the rule with numbers (max gap to fill, when a window is dropped), status accepted with KW, and #18 implements it.
- **Depends on:** #17, #18, T
- **Owner suggestion:** Nooshin leads, team decides. Alex updates the board.

### T · Research: gap analysis of current studies

- **Goal:** Know what current studies do (method, horizon, metric, data gaps) and where our project adds something.
- **Tasks:**
  - Collect recent papers (GFZ, NASA, NOAA, ML forecasts of Kp/Hp30).
  - One table row per study.
  - Note how each study handles missing solar wind data (input for S).
- **Input → Output:** papers → `Nooshin/gap_analysis.md` with a table: study · method · horizon · metric · gap handling · what is missing
- **Done when:** the file is on `main`, and S and U link to it.
- **Depends on:** –
- **Owner suggestion:** Nooshin (said so on Thu 26.11.).

### U · Docs: short paper about the project

- **Goal:** Document the work so it can be shown outside the course.
- **Tasks:**
  - Outline: question, data, method, baseline, results, comparison with GFZ/NOAA, limits.
  - Fill it from the ADR, the results table and the case studies.
- **Input → Output:** T, #11, #12, K, `09_adr/ADR.md` → paper draft (Markdown or LaTeX)
- **Done when:** a draft with all outline sections exists and the team has read it.
- **Depends on:** T, #11, #12, K
- **Owner suggestion:** open (decided Thu 26.11. that a paper is written, no owner named).

---

## Already covered, no new issue needed

| Topic | Covered by |
|---|---|
| Persistence baseline | #11 |
| Newell physics baseline | #1 |
| Storm case studies | #12 |
| PatchTST, TFT, Chronos-2, TCN/GRU | #5, #6, #14, #15 |
| Live data download script | #4 (but L, M, O are separate steps after it) |
| Feature engineering in general | #16 (F is the shared code module, #16 the feature ideas) |
