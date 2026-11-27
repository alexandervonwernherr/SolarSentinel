# Architecture Decisions – SolarSentinel

All team decisions in one file (issue #9). **Part 1** is the short version: one line per decision. **Part 2** has the background and evidence for each one, linked from the table.

Goal: forecast the **Kp index** (0–9, 3-hour blocks) of the next block from NASA OMNI solar wind data. Terms: [glossary](_visuals/glossary.md).

**Status:** ✅ decided · ⚠️ proposed / open · ↩️ replaced
**Dates:** calendar week (KW), at most with the day. First draft KW 48 (Wed 25.11.), first team decisions KW 48 (Thu 26.11.).

---

## Part 1 · Short version

| # | Decision | Status | Discussed | Evidence |
|---|---|---|---|---|
| ADR-001 | **Target:** official Kp of the 3-hour block that contains issue time + 1 h. Regression, storm alert at Kp ≥ 5 | ⚠️ proposed | KW 48 (Wed) | [→](#adr-001-target) |
| ADR-002 | **Splits by year:** train 1995–2015 · validation 2016–2020 · test 2021–2025, with gaps at the borders | ⚠️ proposed | KW 48 (Wed) | [→](#adr-002-splits-by-year) |
| ADR-003 | **Baseline:** persistence (last completed Kp block) is the reference. **RMSE** is the comparison metric | ⚠️ baseline proposed · ✅ RMSE | KW 48 (Wed, Thu) | [→](#adr-003-baseline-and-metric) |
| ADR-004 | **Leakage rules:** test used once, no storm indices as input, only past data, **GFZ forecast never an input** | ⚠️ rules 1–7 proposed · ✅ rule 8 | KW 48 (Wed, Thu) | [→](#adr-004-leakage-rules) |
| ADR-005 | **Issue time and lead time:** main score 60 min before block start | ⚠️ open: horizon named differently in the meetings | KW 48 (Wed, Thu) | [→](#adr-005-issue-time-and-lead-time) |
| ADR-006 | **Inputs:** 1-minute data summarised in 30 min and 3 h windows that end at the issue time | ⚠️ proposed | KW 48 (Wed) | [→](#adr-006-inputs) |
| ADR-007 | **Data gaps:** small gaps filled, rule for large gaps; skip forecasts with too little data | ⚠️ small gaps discussed · large gaps: KW 49 (Mon 30.11.) | KW 48 (Thu) | [→](#adr-007-data-gaps) |
| ADR-008 | **Shared code:** one loading and feature code; **all models use the same feature set** | ⚠️ module proposed · ✅ same feature set | KW 48 (Wed, Thu) | [→](#adr-008-shared-code-and-feature-set) |
| ADR-009 | **Packages:** `netCDF4` in the main dependencies, ML libraries in their own uv group | ⚠️ proposed | KW 48 (Wed) | [→](#adr-009-packages) |
| ADR-010 | **One notebook per model**, untuned baseline first, models saved in `_models/` | ✅ decided | KW 48 (Thu) | [→](#adr-010-one-notebook-per-model) |

### Open questions

1. Target and horizon: Kp of the next block (ADR-001) or Hp30 at t+30/60 min (proposal in [info.html](_visuals/info.html#proposals))? Lead time < 1 h, 1–2 h or about 5 h?
2. Where do the split years 2016–2020 / 2021–2025 come from? Not in the plan PDF.
3. Kp source: OMNI2 hourly `kp` or GFZ definitive Kp? Which version do we cite?
4. Publication delay of Kp for the persistence input?
5. AE: keep as an experiment or drop?
6. Storm threshold Kp ≥ 5 or ≥ 5- (4.67)?
7. Warning-time wording: 30–90 min (project) or 15–60 min (NOAA for DSCOVR)?
8. Who owns the `torch` line in `pyproject.toml`, and which uv group?

---

## Part 2 · Background and evidence

Sources: the forecasting plan (`Nooshin/Solar Sentinel_forcasting_plan.pdf`), the proposal (`Solar Sentinel Live Geomagnetic Storm Forecasting.pdf`), GitHub issue #9, the notebooks on `main` and the team meetings of KW 48. Numbers come from saved notebook outputs.

### ADR-001 Target

- **Background:** plan and proposal both say: predict the official Kp of the 3-hour block that contains issue time + 1 h. The first notebook (`SolarSentinel.ipynb`) predicted AE instead, a different 1-minute index of the auroral zone. README, dashboard and the storm scale G1–G5 all use Kp.
- **Decision (proposed):** Kp of the block containing issue time + 1 h, regression, alert at predicted Kp ≥ 5. Block borders: 15:00 belongs to 15:00–18:00. First Kp source: OMNI2 hourly `kp`, later checked against GFZ definitive Kp.
- **Alternatives:** AE as main target (not what the project promises), Kp of the next full block (cleaner forecast, differs from the plan), storm yes/no only (too few storms).
- **Consequence:** one row per issue time; many issue times share one target block, so a block must stay in one split. Kp is a label, never an input (ADR-004).

### ADR-002 Splits by year

- **Background:** issue #9 lists two versions. The plan PDF gives no years, only the rule: earlier years train, later years validate, a final test period stays untouched, blocks are never cut. The notebook used different years and a random-like 80/20 row split.
- **Decision (proposed):** train 1995–2015, validation 2016–2020, test 2021–2025 (used once, at the end), 2026 and the live log reported separately. A gap of one block plus one input window at each border.
- **Alternatives:** notebook years (drop 2020–2023 without a reason), random split (not allowed for time series), rolling validation (good extra check, more work).
- **Consequence:** the test period holds the maximum of solar cycle 25 with the May 2024 storm; validation is the quiet end of cycle 24, so storm counts per split must be reported.
- **Current state:** the model notebooks use a draft split on four cleaned years (train 2003 + 2024, test 2022 + 1989) until the full history is cleaned (KW 49).

### ADR-003 Baseline and metric

- **Background:** the plan asks "do we beat persistence?". The first notebook only compared with the mean (DummyRegressor). Issue #11 already assumes persistence.
- **Decision (proposed):** persistence is the reference; every model is compared on the same issue times. DummyRegressor may stay as a sanity line.
- **Decided KW 48 (Thu 26.11.):** ✅ **RMSE** is the metric for comparing models. MAE, R², bias and the storm metrics (recall, precision, F2) are reported as extra columns.
- **Consequence:** a high R² against the mean can still be worse than persistence. Every model writes its row to `_models/results.csv`.

### ADR-004 Leakage rules

- **Background:** leakage means the model sees information it would not have at forecast time. The first notebook used the test set for early stopping, kept future AE columns in the inputs and predicted the same minute as the inputs. Its R² of 0.89 is therefore not a forecast result.
- **Rules (proposed 1–7):**
  1. The test period is used once; tuning and thresholds use validation only.
  2. No geomagnetic index of the target block or later as input (Kp, ap, Dst, SYM-H, ASY-H, AE, AL, AU, PCN).
  3. The only Kp input is the last completed block.
  4. Every input uses data up to the issue time only.
  5. Target columns are never in X; X is built from an allow-list.
  6. Scaling and imputation are fitted on train only.
  7. Cut the data at an issue time and rebuild the features: they must not change.
- **Decided KW 48 (Thu 26.11.):** ✅ **rule 8:** the GFZ forecast is the opponent we compare with, never a model input.
- **Consequence:** `_models/helper.py` checks rule 2 when it builds the data set; the feature list is an allow-list (`_models/features_v1.py`).

### ADR-005 Issue time and lead time

- **Background:** with "block containing issue time + 1 h" the real lead time changes: sometimes the block has already started. The plan asks to report these cases separately and to use one fixed issue time per block for the main score.
- **Decision (proposed):** training may use many issue times per block; the main score uses one issue time per block, 60 min before block start. Extra score split into "block started" and "not started".
- **Open after KW 48:** the meetings name different horizons (under 1 h, 1–2 h, more than 1 h, about 5 h). Linked to the Kp vs. Hp30 question. Needs one decision.

### ADR-006 Inputs

- **Background:** OMNI 1-minute data, already shifted to the bow shock. The first notebook used single minutes and 1-minute slopes, no windows. Plan and proposal ask for statistics over the last 30 min and 3 h.
- **Decision (proposed):** keep 1-minute data as source; build window features that end at the issue time; the same feature code for training, replay and live. Start year 1995 after a coverage check.
- **Alternatives:** raw minutes only (noisy), hourly OMNI2 from 1963 (more years, no detail inside the hour), sequence models on raw windows (stage 02, after the boosted model works).
- **Current state:** feature set v1 with 39 window features, see [`_data/features.md`](_data/features.md) section 6.

### ADR-007 Data gaps

- **Background:** the magnetic field misses about 7 %, speed and density about 20 % of the minutes. The first notebook did nothing about it. The plan asks for a reproducible rule to accept, flag or skip a window.
- **Proposal:** no interpolation that uses later points; window features from valid minutes only, plus `coverage` as a feature; skip a forecast if the 30 min window has < 50 % or the 3 h window < 70 % data; report how many forecasts were skipped.
- **Discussed KW 48 (Thu 26.11.):** small gaps are interpolated; large gaps need a new method, decision moved to **KW 49 (Mon 30.11.)**. Data cleaning is done by Karl and Alex together; cleaned data is saved as Parquet and checked on other data too. Note: for live use, filling may only use past values.
- **Consequence:** the dashboard shows "stale data" instead of a forecast from too little data.

### ADR-008 Shared code and feature set

- **Background:** the first loading and feature cells were copied 1:1 into three notebooks; a fix in one was lost in the others.
- **Decision (proposed):** one small shared module for loading, target, features and split; notebooks only import it.
- **Decided KW 48 (Thu 26.11.):** ✅ all models use exactly the same feature set.
- **Current state:** `_models/helper.py` (data set, split, metrics, `save_result`) and `_models/features_v1.py` (the feature list).

### ADR-009 Packages

- **Background:** the uv check for issue #8 found `netCDF4` missing (used in Nooshin's data overview notebook). A `torch` line appeared in `pyproject.toml`; no notebook imports torch yet. It is now on `main`.
- **Decision (proposed):** `netCDF4` into the main dependencies; torch and other ML libraries into their own `ml` group, added when a notebook needs them. Commit `pyproject.toml` and `uv.lock` together.
- **Risk:** Python 3.14 is new; some ML libraries may not have wheels yet.

### ADR-010 One notebook per model

- **Status:** ✅ decided KW 48 (Thu 26.11.)
- **Background:** several models are tried in parallel (persistence, Newell, LightGBM, PatchTST, TFT, Chronos-2, TCN/GRU). Without one layout the results cannot be compared, and tuning would start before a fair baseline exists.
- **Decision:** one notebook per model in `_models/`, numbered by stage (00 baseline, 01 better model, 02 duel without feature tuning, 03 best model with feature tuning). Every model starts untuned. Comparison by RMSE on the same feature set. Trained models are saved in `_models/`.
- **Consequence:** the model overview lives in [info.html](_visuals/info.html#models); `_models/compare_models.ipynb` and the dashboard read `results.csv`.

### Side findings (not decisions)

- `update_data.py`: duplicated imports and an indented block inside the download loop. Works, but should be tidied (Alex).
- The Kp comment in `update_data.py` was wrong (Kp·10 uses 23 = 2+, 27 = 3-); fixed KW 48 (#19).
- `SolarSentinel.ipynb` imports metrics it does not use.
