# Architecture Decisions – SolarSentinel

All team decisions in one file (issue #9). **Part 1** is the short version: one line per decision. **Part 2** has the background and evidence for each one, linked from the table.

Goal: forecast the **Kp index** (0–9, 3-hour blocks) of the next block from the solar wind measured at L1. Terms: [glossary](_visuals/glossary.md).

**Status:** ✅ decided · ⚠️ open · ↩️ replaced
**Dates:** calendar week (KW). First draft KW 48 (Wed 25.11.); decisions implemented in Nooshin's notebooks 01–08 (KW 49–50); this update KW 50 (Fri 11.12.).

---

## Part 1 · Short version

| # | Decision | Status | Where it is implemented | Evidence |
|---|---|---|---|---|
| ADR-001 | **Target:** definitive Kp of the 3-hour block that starts 59 min after the forecast. Regression; storm = Kp ≥ 5- (4.67, NOAA G1) | ✅ KW 49 | notebook 03 | [→](#adr-001-target) |
| ADR-002 | **Splits by year:** train 1995–2015 · validation 2016–2020 · test 2021–2025 · holdout 2026 (1 Jan–29 Oct) | ✅ KW 49 | notebook 03 | [→](#adr-002-splits-by-year) |
| ADR-003 | **Baseline and metric:** persistence is the reference, **RMSE** is the comparison metric; warnings scored with HSS | ✅ KW 48–49 | notebooks 03, 07 | [→](#adr-003-baseline-and-metric) |
| ADR-004 | **Leakage rules:** test used once, no geomagnetic index as input, only past data, **GFZ/NOAA forecast never an input** | ✅ KW 48–49 | notebook 03 | [→](#adr-004-leakage-rules) |
| ADR-005 | **Issue time:** one forecast per block, 60 min before block start (02, 05, …, 23 UTC) | ✅ KW 49 | notebook 03 | [→](#adr-005-issue-time-and-lead-time) |
| ADR-006 | **Inputs:** the last 180 one-minute values; sequence models read them directly, tree models use 68 window features | ✅ KW 49 | notebooks 03, 04, 05 | [→](#adr-006-inputs) |
| ADR-007 | **Data gaps:** short gaps filled from the past only, longer gaps stay missing; forecast only with ≥ 144 of 180 minutes | ✅ KW 49 | notebooks 02, 03 | [→](#adr-007-data-gaps) |
| ADR-008 | **Shared code and data:** one set of prepared inputs that every model loads (release `data-v1`) | ✅ KW 49 | notebook 03 | [→](#adr-008-shared-code-and-data) |
| ADR-009 | **Packages:** uv, Python 3.14; `torch` for training only, the web app runs without it | ⚠️ `torch` still in the main dependencies | `pyproject.toml` | [→](#adr-009-packages) |
| ADR-010 | **One notebook per step**, untuned baseline first | ↩️ replaced: notebooks 01–09 in `Nooshin/` instead of `_models/` | `Nooshin/` | [→](#adr-010-one-notebook-per-step) |
| ADR-011 | **Final model:** GRU seed ensemble (3 seeds), test RMSE 0.771 | ✅ KW 50 | notebook 07 | [→](#adr-011-final-model) |
| ADR-012 | **Warning and interval:** warn when the upper 90 % quantile ≥ 5.15; 80 % interval | ✅ KW 50 | notebooks 07, 08 | [→](#adr-012-warning-rule-and-interval) |
| ADR-013 | **Web app:** Streamlit app with live NOAA data; phone page via `?view=mobile` | ✅ KW 50 | `Nooshin/app/`, `_visuals/web-app/` | [→](#adr-013-web-app) |

### Open questions

1. `torch` in the main dependencies or in its own group (ADR-009)?

Answered since KW 48: target and horizon (ADR-001, ADR-005), split years (ADR-002), Kp source (ADR-001), publication delay of Kp (ADR-004), AE (ADR-011), storm threshold (ADR-001), warning-time wording (ADR-005).

---

## Part 2 · Background and evidence

Sources: the forecasting plan (`Nooshin/Solar Sentinel_forcasting_plan.pdf`), issue #9, the team meetings of KW 48–50 and the saved outputs of Nooshin's notebooks (`Nooshin/results/`, handoff files `notebook_0X_handoff.json`, `Nooshin/app/model/*.json`).

### ADR-001 Target

- **Decision:** the **definitive Kp** (OMNI2 word 39, exact thirds, distributed from GFZ Potsdam) of the official 3-hour block that starts 59 min after the forecast is available. Regression, plus a storm probability.
- **Storm level:** Kp ≥ 5- (4.67, NOAA G1) is the main level; Kp ≥ 5o is a sensitivity check.
- **Checked:** the GFZ files pass all format checks against OMNI2 (notebook 03b).
- **Replaced options:** AE as main target (first notebook), Hp30 at t+30/60 min (KW 48 proposal). Hp30, Hp60, SYM-H and AE became extra targets of the multi-task GRU (notebooks 03b, 05b).

### ADR-002 Splits by year

- **Decision:** split by the start of the target block: train 1995–2015, validation 2016–2020 (all tuning and thresholds), test 2021–2025 (used once, in notebook 07), holdout 1 Jan–29 Oct 2026 (reported separately).
- **Why these years:** usable 1-minute solar wind starts in 1995; the test period holds the maximum of solar cycle 25 with the May 2024 storm.
- **Consequence:** validation is the quiet end of cycle 24 (storm base rate 2.4 % of blocks), so storm counts are reported per split.

### ADR-003 Baseline and metric

- **Decision:** persistence (Kp of the last completed block) is the reference; every model is scored on the same blocks. **RMSE** of Kp is the main metric (decided KW 48). Warnings: HSS, POD, FAR, onset POD; intervals: mean interval score; probabilities: Brier score.
- **Result (test 2021–2025, notebook 07):** persistence 1.133 · Newell regression 0.917 · LightGBM 0.787 · GRU seed ensemble 0.771.

### ADR-004 Leakage rules

1. The test period is used once; tuning and thresholds use training (out-of-fold) and validation only.
2. Never an input: `ae, al, au, sym_h, asy_h, pc_n, dst, ap, kp` of the target block or later.
3. The only Kp input is the last completed block. It ended 121 min before the forecast, so it is published in time (in live use: NOAA's estimate; using the GFZ nowcast instead of the final Kp costs nothing measurable, `nowcast_operational_changes.csv`).
4. Every input uses data up to the issue minute only.
5. Features are computed from original observations only.
6. Scaling and imputation are fitted on training data only.
7. **The GFZ and NOAA forecasts are opponents, never inputs** (decided KW 48).

### ADR-005 Issue time and lead time

- **Decision:** one forecast per official Kp block, issued 60 min before block start (02, 05, …, 23 UTC); the data are available one minute later, so the lead time to the block start is 59 min.
- **Wording:** "about one hour before the block starts". The solar wind itself needs 30–90 min from L1 to Earth, depending on its speed.

### ADR-006 Inputs

- **Source:** OMNI 1-minute data, shifted to the bow shock; in live use NOAA real-time data from L1, shifted the same way (distance ÷ speed).
- **Sequence models (GRU, TCN, PatchTST):** the last 180 minutes of Bz, speed, density, By, |B| and Newell coupling, plus masks for missing minutes, and five static inputs (last Kp, season, time of day).
- **Tree models (LightGBM, TabPFN-2):** 68 window features (feature set v1 with 39 features + 29 more) over 30 min and 3 h, each needing at least half of its window observed.

### ADR-007 Data gaps

- **Decision (notebook 02):** gaps of up to 20 min inside a window and up to 4 min at its end are filled; Bz and density with SAITS, the rest by carrying the last value forward. By and |B| are never filled. Longer gaps stay missing.
- **Forecast only when:** at least 144 of the 180 minutes are jointly observed and one of them lies in the last 5 minutes.
- **Consequence:** a 3-hour outage (for example NOAA, 07.12.2026 01:57–04:08 UTC) cannot be filled; the app says so instead of forecasting.

### ADR-008 Shared code and data

- **Decision:** notebook 03 writes one set of inputs (sequence windows, feature table, target table) with checksums; every model notebook loads it. The files are published as GitHub release `data-v1`.
- **Replaces:** `_models/helper.py` and `_models/features_v1.py` (draft stage, KW 48).

### ADR-009 Packages

- **Decision:** uv with Python 3.14; `pyproject.toml` and `uv.lock` are committed together; notebook tools in the `dev` group.
- **Open:** `torch` is in the main dependencies but only needed for training (notebooks 05, 05b). The web apps run the GRU in NumPy and have their own `requirements.txt`.

### ADR-010 One notebook per step

- **Decided KW 48:** one notebook per model in `_models/`, untuned baseline first.
- **Replaced KW 49:** one notebook per step in `Nooshin/` (01 data overview → 02 cleaning and imputation → 03 targets, features, baselines → 04 LightGBM → 05 sequence models → 06 foundation models → 07 final test → 08 app preparation → 09 web app). The `_models/` notebooks are the draft stage.

### ADR-011 Final model

- **Decision:** the **GRU seed ensemble**: three GRUs (seeds 43, 143, 243, 2 layers, 64 units), their mean is the forecast.
- **Evidence (test 2021–2025, `paper_table_test_and_holdout.csv`):** RMSE 0.771 (persistence 1.133, LightGBM 0.787, TCN 0.785, PatchTST 0.809, TabPFN-2 0.801, Chronos-2 fine-tuned 0.844); holdout 2026: 0.753. Significantly better than LightGBM in RMSE, not in warning skill (hypotheses H1, H2).
- **Not taken:** the multi-task GRU (with Hp30, Hp60, SYM-H, AE as extra targets): 0.776 vs. 0.777 for the single-task GRU (mean of 3 seeds), no real gain. TFT was not trained (#6).
- **Second opinion:** LightGBM stays in the app next to the GRU.

### ADR-012 Warning rule and interval

- **Decision:** warn when the ensemble's upper 90 % quantile of Kp ≥ 5.15. Fixed on out-of-fold training forecasts 1995–2015; the 80 % interval chosen on validation 2016–2020.
- **Result (test 2021–2025):** HSS 0.543, POD 0.627, FAR 0.486, onset POD 0.345; the 80 % interval covers 80.4 % of the blocks.
- **Against NOAA's 3-day forecast** (8,037 common blocks, `swpc_comparison.csv`): HSS 0.541 vs. 0.214.

### ADR-013 Web app

- **Decision:** one Streamlit app shows the live forecast from NOAA data, the storm replay, the what-if lab and the evaluation. Model and data files are checked by SHA-256 at start (`manifest.json`).
- **Versions:** `Nooshin/app/` (notebooks 08–09) and Karl's version `_visuals/web-app/`, built on it ([sunamp.streamlit.app](https://sunamp.streamlit.app)); phones get one compact page, `?view=mobile` / `?view=desktop` switches by hand (#26).
- **Limits shown in the app:** the strongest storms come out too low; the first block of a sudden storm is often missed, because its solar wind has not reached L1 yet.

### Side findings (not decisions)

- `update_data.py`: duplicated imports and an indented block inside the download loop. Works, but should be tidied (Alex).
- The Kp comment in `update_data.py` was wrong (Kp·10 uses 23 = 2+, 27 = 3-); fixed KW 48 (#19).
