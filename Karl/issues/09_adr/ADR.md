# Architecture Decisions – SolarSentinel (issue #9)

|                                      |                                                                                                                                                                    |
| ------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **In one sentence**                  | The team must agree nine rules (target, splits, baseline, leakage, inputs, gaps, shared code, packages) before the forecast code is built.                         |
| **Why it matters for SolarSentinel** | The goal is a Kp forecast about 1 h ahead. Without these rules a score can look good but not be a real forecast ("leakage"). Team results also cannot be compared. |
| **What Karl must decide / do**       | Nothing alone. Bring this draft to the team call. After the call: set each status, link the ADRs from issue #9, and ask Nooshin about the split years (ADR-002).   |

Goal: forecast the **Kp index ~1 h ahead** from NASA OMNI solar wind data.
Kp = global storm index, 0–9, in 3-hour blocks. Terms: [glossary](../../glossary.md).

**First draft KW 48 (Wed 25.11.).** Each ADR gives a recommendation with reasons and evidence.

**Dates:** every decision says in which calendar week (KW) it was discussed, at most with the day. No times.
**KW 48 team meeting (Thu 26.11.):** first decisions, marked ✅ below. Source: meetlens summaries of the meeting, checked by Karl.

**Status:** ✅ accepted · ⚠️ proposed / open · ↩️ replaced

**Cell numbers** below are the 0-based index in the `.ipynb` file. The number in brackets is the position when you count from 1 in Jupyter. Evidence details: [NOTES.md](NOTES.md).

| # | Decision | Status | Discussed |
| --- | --- | --- | --- |
| [ADR-001](#adr-001-target-official-kp-of-the-block-containing-issue-time--1-h) | Target: official Kp of the block containing issue time + 1 h | ⚠️ proposed, to decide in team call | KW 48 (Wed 25.11.) |
| [ADR-002](#adr-002-time-based-splits-by-year) | Time-based splits by year | ⚠️ proposed, to decide in team call | KW 48 (Wed 25.11.) |
| [ADR-003](#adr-003-baseline-persistence-of-the-last-completed-kp) | Baseline: persistence of the last completed Kp | ⚠️ proposed · ✅ RMSE as comparison metric | KW 48 (Wed 25.11., Thu 26.11.) |
| [ADR-004](#adr-004-leakage-rules) | Leakage rules | ⚠️ proposed · ✅ rule 8: GFZ forecast never an input | KW 48 (Wed 25.11., Thu 26.11.) |
| [ADR-005](#adr-005-issue-time-and-lead-time-definition) | Issue time and lead time definition | ⚠️ open: horizon named differently in the meetings | KW 48 (Wed 25.11., Thu 26.11.) |
| [ADR-006](#adr-006-inputs-1-minute-data-summarised-in-windows-ending-at-issue-time) | Inputs: 1-minute data, summarised in windows ending at issue time | ⚠️ proposed, to decide in team call | KW 48 (Wed 25.11.) |
| [ADR-007](#adr-007-handling-of-nan-gaps) | Handling of NaN gaps | ⚠️ small gaps: interpolate (discussed) · large gaps: decision Mon 30.11. | KW 48 (Thu 26.11.) → KW 49 (Mon 30.11.) |
| [ADR-008](#adr-008-one-shared-loading-and-feature-code) | One shared loading and feature code | ⚠️ proposed · ✅ all models use the same feature set | KW 48 (Wed 25.11., Thu 26.11.) |
| [ADR-009](#adr-009-which-packages-and-in-which-group) | Which packages, and in which uv group | ⚠️ proposed, to decide in team call | KW 48 (Wed 25.11.) |
| [ADR-010](#adr-010-one-notebook-per-model-untuned-baseline-first) | One notebook per model, untuned baseline first | ✅ decided | KW 48 (Thu 26.11.) |

---

## ADR-001: Target – official Kp of the block containing issue time + 1 h

- **Status:** ⚠️ proposed, to decide in team call
- **Context:**
  - The plan (Nooshin, `Solar Sentinel_forcasting_plan.pdf`, sections 1–2) and the proposal (`Solar Sentinel Live Geomagnetic Storm Forecasting.pdf`, page 2, "Approach") both say: predict the **official Kp of the 3-hour UTC block that contains issue time + 1 h**.
  - `SolarSentinel.ipynb` does something else:
    - Cell 4 [5] builds `ae_future_mean` (mean AE over the next 30 min) and `logae_target` (log1p of it).
    - Cell 7 [8] trains on **same-minute `ae`**.
    - Cell 8 [9] trains on `logae_target`.
  - **AE** is a different index: 1-minute, auroral zone (see `ae` in the [glossary](../../glossary.md)).
  - **Kp** is global, 3-hourly, 0–9. The README, the dashboard and the storm levels G1–G5 all use Kp.
- **Decision (recommended):** Target = official Kp (0–9) of the block that contains issue time + 1 h. Regression. Storm alert = predicted Kp ≥ 5.
  - Boundary rule from the plan: 15:00 belongs to the block 15:00–18:00.
  - Kp source for the first model: OMNI2 hourly `kp` (already in `omni_all.csv`, via `update_data.py`). Later: check it against GFZ definitive Kp, and write down which version is used (plan, section 3).
- **Alternatives:**
  - AE future mean (notebook): a good minute signal, but not what the project promises. It cannot be checked against official Kp or NOAA forecasts. Could stay as an **extra experiment**, or as an input-side helper target. Not the main target.
  - Kp of the next full block: always 1–4 h ahead. A cleaner "true forecast", but it differs from the plan. Can be reported as the "advance warning" subset (ADR-005).
  - Classification only (storm / no storm): too few storms. Regression + threshold gives both.
- **Consequences:**
  - Cells 4 and 7–8 of `SolarSentinel.ipynb` need a new target column.
  - One row per issue time. Many issue times share one target block (important for splits, ADR-002).
  - `kp` in `omni_all.csv` is the hourly OMNI2 value, repeated for every minute by `merge_asof` (it joins each minute to the latest earlier hourly value). Every minute of a block carries the same Kp. That is fine as a **label**, but **never** as an input (ADR-004).

## ADR-002: Time-based splits by year

- **Status:** ⚠️ proposed, to decide in team call
- **Context:**
  - Issue #9 lists two versions:
    - **Plan:** 1995–2015 / 2016–2020 / 2021–2025.
    - **Notebook:** 1995–2015 / 2016–2019 / 2024–2025.
  - **Where the years come from:** the plan PDF names no years. It only says: earlier years train, later years validate, a final test period stays untouched, and blocks must not be cut by a split (section 9.1). The plan years come from issue #9 itself. **To confirm with Nooshin.**
  - Notebook cell 8 [9]: train `1995-01-01:2015-12-31`, val `2016-01-09:2019-12-31`, test `2024-01-09:2025-12-31`.
    - The comment says "test: 2020-2025", the code says 2024.
    - 2020–2023 is not used at all.
    - The start day "-09" looks like a typo.
  - Notebook cell 7 [8] uses a third split: first 80 % of rows train, last 20 % test (roughly mid-2020 to 2026). No validation set.
- **Decision (recommended):** Plan version.

  | Part | Years | Use |
  | --- | --- | --- |
  | Train | 1995-01-01 – 2015-12-31 | fit models |
  | Validation | 2016-01-01 – 2020-12-31 | early stopping, tuning, alert threshold |
  | Test | 2021-01-01 – 2025-12-31 | **once**, at the end (week 4) |
  | Live-like extra | 2026 data + live log | report separately |

  - Leave a gap of at least one block + one input window (e.g. 6 h) at each border. No target block and no input window crosses a split.
- **Alternatives:**
  - Notebook version: drops 2020–2023 without a reason. Test covers only 2 years.
  - Random / 80-20 row split: not allowed for time series. Neighbouring minutes are almost the same.
  - Rolling-origin validation (move the validation window forward): suggested in plan 9.1. Good as an extra check, more work.
- **Consequences:**
  - Test 2021–2025 holds the rise and maximum of solar cycle 25 (incl. the G5 storm of May 2024). Validation 2016–2020 is the quiet end of cycle 24 with few storms. So the alert threshold is tuned on few storms. Report storm counts per split (plan 9.1).
  - Solar-cycle and May 2024 facts are general knowledge, not from the repo.
  - Everyone uses the same split, so results are comparable.

## ADR-003: Baseline – persistence of the last completed Kp

- **Status:** ⚠️ proposed, to decide in team call
- **Context:**
  - **Persistence** = carry forward: the next block gets the same Kp as the last completed one.
  - Plan section 8 and proposal page 2: first baseline = **carry forward the last available Kp of a completed block**. The project question itself is "do we beat persistence?" (plan section 1).
  - Notebook: cell 7 [8] only prints `y_test.std()` as "mean-prediction baseline". Cell 8 [9] uses `DummyRegressor` (predicts the train mean).
  - Issue #11 ("Shared evaluation: persistence baseline + results table") already assumes persistence.
- **Decision (recommended):** Persistence is **the** baseline. Every model is compared with it on the same issue times. `DummyRegressor` may stay as a sanity line in the results table, not as the reference.
  - "Last completed" = the last block that ended before the issue time. If a publication delay is assumed, write it down (plan 5.3).
  - Metrics (plan 9.2): MAE, RMSE, mean signed error (also on storm blocks), recall / precision / missed storms / false alarms for Kp ≥ 5, warning time.
- **Alternatives:**
  - DummyRegressor only: too easy to beat. Kp changes slowly, so the mean is a weak reference and gives an optimistic picture.
  - NOAA 3-day forecast: a good external yardstick (plan section 3), but only where old forecasts can be found. Extra, not main.
- **Consequences:** a model with "R² 0.89 vs mean" can still be worse than persistence. The results table needs a persistence column (issue #11).
- **Decided KW 48 (Thu 26.11.):** ✅ RMSE is the metric for comparing the models. The other metrics above stay as extra columns.

## ADR-004: Leakage rules

- **Status:** ⚠️ proposed, to decide in team call
- **Context:** **Leakage** = the model sees information it would not have at forecast time. In the notebook we found three leaks.

  | Where | What | Effect |
  | --- | --- | --- |
  | `SolarSentinel.ipynb` cell 7 [8] | test set is the LightGBM `eval_set` for early stopping (stopped at iteration 501 on test RMSE) | test score is optimistic |
  | cell 7 [8] | `ae_future_mean` and `logae_target` (made in cell 4 [5], run before: exec count 45 → 47) are **not dropped** from X | the model sees the future AE mean (t, t+30 min] while predicting AE at t |
  | cell 7 [8] | target = `ae` at the same minute as the inputs | nowcast, not a forecast |

  So the printed R² 0.8904 (RMSE 70.8 vs std 213.5) is **not** a forecast result.
- **Decision (recommended):** these rules hold for every notebook and model.
  1. The test period is used **once**. Early stopping, tuning, feature choice and the alert threshold use **validation only**.
  2. No index of the target block or later as input: running Kp, `ap`, `dst`, `sym_h`, `asy_h`, `ae`, `al`, `au`, `pc_n` (and Kp_Sum, ap_Mean, Cp, C9 from the proposal).
  3. The **only** Kp input is the last completed block (same as the baseline).
  4. Every input uses data with time ≤ issue time. No centred windows, no `shift(-n)`, no interpolation that uses later points.
  5. Target columns (`*_future_*`, `*target*`) are never in X. Build X from an **allow-list** of feature names, not a drop-list.
  6. Scaling, imputation etc. are fitted on train only.
  7. Check from the plan (section 6): cut the data at an issue time, rebuild the features. They must not change.
  8. ✅ **Decided KW 48 (Thu 26.11.):** the GFZ forecast is only the opponent we compare with. It is never a model input (missing issue K).
- **Alternatives:** keep geomagnetic indices of past blocks (e.g. last completed `dst`) as inputs. Possible later, but only with the same "completed before issue time" rule. Decide per feature.
- **Consequences:** the cell 7 [8] result must not be shown as a model score. Its drop-list approach is replaced by an allow-list (ADR-008).

## ADR-005: Issue time and lead time definition

- **Status:** ⚠️ proposed, to decide in team call
- **Context:**
  - **Issue time** = the moment the forecast is made. **Lead time** = time from issue time to the block start.
  - Plan section 2: with "block containing issue time + 1 h", the real lead time changes. Example: issue at 10:30, block 09:00–12:00 has **already started**. Issue at 14:00, block starts in 1 h. The plan asks to report these cases separately.
  - Notebook cell 4 [5] uses H = 30 min ("try 60 as well"), a sliding mean, not a Kp block.
  - Plan 9.2: for the main comparison use **one fixed issue time per block**, so busy blocks do not count more.
- **Decision (recommended):**
  - Training rows: one issue time per minute is allowed (more data), but rows of one block stay in one split.
  - Main score: one fixed issue time per block, **60 min before block start** (e.g. 14:00 for 15:00–18:00). This is the honest "early warning".
  - Extra score: all minute issue times, split into "block already started" vs "block not started yet".
- **Alternatives:** score all minute rows together. This mixes nowcast and forecast: the started-block rows look better than the real warning.
- **Open after KW 48:** the meetings name different horizons: "less than 1 h" and "about 5 h" (Thu 26.11. morning), "next 1–2 h" and "more than 1 h" (Thu 26.11. late morning). Same conflict as Kp vs. Hp30 (missing issue A). Needs one decision.
- **Consequences:** the evaluation code (issue #11) needs a column `minutes_to_block_start`.

## ADR-006: Inputs – 1-minute data, summarised in windows ending at issue time

- **Status:** ⚠️ proposed, to decide in team call
- **Context:**
  - Data: OMNI 1-minute (`update_data.py`). Times already shifted to the bow shock (plan 5.2).
  - Notebook cells 3–4 [4–5]: one row = one minute. Features = raw values of that minute + `b_sum` + 1-minute slopes (`diff`). No windows yet.
  - Plan section 7 / proposal: median, min, max, std of speed, density, Bz over the **last 30 min and last 3 h**. Also: minutes with Bz < 0, longest southward run, sum of southward Bz, speed × southward Bz, dynamic pressure, slopes over 10–30 min.
  - Proposal: the live app uses a **sliding 3-hour window** of 1-minute data. Old minutes drop out as new ones arrive.
- **Decision (recommended):** keep 1-minute data as the source. Build features as windows (30 min + 3 h) that **end at the issue time**. Same feature function for training, replay and live (plan section 7). Start year 1995 (as in notebook cell 2 [3]). Confirm with a coverage check per year.
- **Alternatives:**
  - Raw 1-minute values only (notebook now): noisy, misses the duration of southward Bz.
  - Hourly OMNI2 from 1963: more years, but no min/max/slope inside the hour (plan section 3).
  - Sequence models on the raw window (PatchTST / Chronos notebooks, issues #5–6): only after the boosted model works (plan section 8).
- **Consequences:** fewer, more meaningful features. Every feature gets a one-line physical reason (proposal page 2).

## ADR-007: Handling of NaN gaps

- **Status:** ⚠️ proposed, to decide in team call
- **Context:**
  - Cell 2 [3] output: from 16,738,594 rows, the magnetic field has 15,567,549 values (~7 % missing). Speed / density: 13,300,082 (~20 % missing).
  - `update_data.py` turns NASA fill values into NaN (good). The notebook does nothing else:
    - `diff()` slopes become NaN next to gaps.
    - Cell 4 [5] needs 80 % of a 30-min window for `ae_future_mean`.
    - LightGBM eats NaN silently.
  - Plan section 6: needs "a reproducible rule for accepting, flagging, or skipping a window".
- **Decision (recommended):**
  - No interpolation across gaps. Interpolation uses future points (ADR-004 rule 4).
  - Each window feature is computed from valid minutes only. Add `coverage` (share of valid minutes) and `longest_gap` as features.
  - Skip (no forecast) if coverage of the 30-min window < 50 % **or** of the 3-h window < 70 %. These numbers are a first proposal, to tune.
  - Rows with no target (Kp NaN) are dropped from training and scoring.
  - Report how many issue times were skipped (plan: "forecast availability").
- **Alternatives:** forward-fill short gaps (≤ 5 min). Allowed, since it only uses the past. Simple, but hides gaps. Let LightGBM handle NaN: fast, but no rule for the live app.
- **Consequences:** the same rule runs live. The dashboard shows "stale data" instead of a forecast from too little data.
- **Discussed KW 48 (Thu 26.11.):** small gaps are interpolated. For large gaps a new method is needed; the decision is moved to **Mon 30.11. (KW 49)**, Nooshin and team prepare it (missing issue S). Note: interpolation conflicts with "no interpolation across gaps" above when it uses later points. Past-only filling keeps it leak-free.
- **Discussed KW 48 (Thu 26.11.):** data cleaning is done by Karl and Alex together. Cleaned data is saved as a new file (Parquet) and is checked on other data too.

## ADR-008: One shared loading and feature code

- **Status:** ⚠️ proposed, to decide in team call
- **Context:** cells 1–4 [2–5] (imports, CSV → Parquet, `b_sum`, slopes, AE target) are **copied 1:1** in `SolarSentinel.ipynb`, `SolarSentinel_patchTsT.ipynb` and `SolarSentinel_cronos.ipynb`. A fix in one (e.g. the target) is lost in the others. Each notebook rewrites `omni_1995.parquet` again.
- **Decision (recommended):** one small Python module (e.g. `solarsentinel/data.py` and `features.py`) with `load_omni()`, `make_target()`, `make_features()`, `split()`. The Parquet file is built once (script). Notebooks only read it. Owner: Alex.
- **Alternatives:** keep copies and sync by hand (breaks quickly). One big notebook (merge conflicts; the README already needs `nbdime`).
- **Consequences:** live app, replay and notebooks use the same feature code (plan section 7, ADR-006).
- **Decided KW 48 (Thu 26.11.):** ✅ all models use exactly the same feature set. Feature set v1: `Karl/features.md`, section 6.

## ADR-009: Which packages, and in which uv group

- **Status:** ⚠️ proposed, to decide in team call
- **Context:**
  - The uv check for issue #8 (`../08_uv/REPORT.md`) found one missing package: **`netCDF4`**. It reads `.nc` files. It is used in `Nooshin/01_data_overview.ipynb` (4 cells). Without it, that notebook fails on import.
  - `pyproject.toml` has a **local, uncommitted change**: `torch>=2.15.0`. The agents did not make this change. Who added it is unknown.
  - Nothing in the repo imports `torch`, `chronos` or `neuralforecast` yet.
  - Uv groups: `dependencies` = model + dashboard. `dev` = notebooks and plots (README).
- **Decision (recommended):**
  - `netCDF4` → main dependencies (`uv add netCDF4`). It is a runtime package with a small wheel.
  - `torch` and other ML libraries → own group `ml` (`uv add --group ml torch`). Add them only when a notebook really imports them. Default PyPI torch on Windows is CPU only, ~200 MB.
  - The local `torch>=2.15.0` line: keep it out of the main dependencies until a notebook needs it. Move it to group `ml` or remove it. Alex or the team decides.
  - Commit `pyproject.toml` and `uv.lock` together, once, after this decision. Otherwise the torch line gets committed by accident.
- **Alternatives:** `netCDF4` in group `dev` (only one notebook uses it). Possible, but the uv check calls it a runtime package, so main is the choice here.
- **Consequences:** everyone who runs `uv sync` gets the same packages. Issue #8 closes once `netCDF4` is in `uv.lock`. Risk: `requires-python >=3.14` is new. Some ML libraries may lack 3.14 wheels. Test before adding them.

## ADR-010: One notebook per model, untuned baseline first

- **Status:** ✅ decided, KW 48 (Thu 26.11.)
- **Context:** several models are being tried in parallel (Newell #1, PatchTST #5, TFT #6, Chronos-2 #14, TCN/GRU #15, LightGBM). Without a fixed layout the results cannot be compared, and tuning starts before a fair baseline exists.
- **Decision:**
  - One notebook per model.
  - Trained models are saved in `_models/`.
  - Every model starts as an untuned baseline. Tuning comes later, only for the model chosen after the baseline round.
  - Comparison by RMSE (ADR-003) on the same feature set (ADR-008).
- **Alternatives:** one big notebook (merge conflicts); tune each model at once (not comparable, takes long).
- **Consequences:** an overview table of all models is needed (Karl, `Karl/models_overview.md`). Which model gets tuned is still open.

---

## Agenda for the team call

Agenda for the team call (about 45 min). Order = what blocks the most work first.

| # | Topic | Question to decide | Proposed decider | Input |
| --- | --- | --- | --- | --- |
| 1 | ADR-001 Target | Kp of block (issue + 1 h): yes? AE only as experiment? | Nooshin (science), team agrees | plan PDF sec. 1–2 |
| 2 | ADR-005 Lead time | Main score at 60 min before block start? | Nooshin | plan sec. 2, 9.2 |
| 3 | ADR-004 Leakage | Accept rules 1–7? Show cell 7 R² 0.89 as "not a forecast"? | whole team | table in ADR-004 |
| 4 | ADR-002 Splits | Plan split + 6 h gaps? Who checks storm counts per split? | Alex (code), Nooshin (storm count) | issue #9 |
| 5 | ADR-003 Baseline | Persistence as the one reference? Publication delay? | Nooshin; Alex builds it (issue #11) | plan sec. 8 |
| 6 | ADR-006 Inputs | 30 min + 3 h windows; start year 1995? | Nooshin (features), Alex (code) | plan sec. 7 |
| 7 | ADR-007 NaN | Coverage thresholds 50 % / 70 % ok? | Alex | cell 2 [3] output |
| 8 | ADR-008 Shared code | Module yes? Who moves the code? | Alex | 3 notebooks |
| 9 | ADR-009 Packages | `netCDF4` to main? Keep, move or remove the local `torch` line? | Alex (code), team | uv check (08_uv) |

---

## Next steps

| Step | Who | Done when |
| --- | --- | --- |
| Hold the team call with the agenda above. | Team | every agenda row has an answer |
| Confirm the plan split years 2016–2020 and 2021–2025 with Nooshin. | Karl asks, Nooshin answers | answer in writing (ADR-002) |
| Check who added the local `torch>=2.15.0` line in `pyproject.toml`. | Alex | owner known, line kept, moved or removed |
| Set each ADR status to ✅ or ↩️ with date and names. | Karl | all nine rows updated |
| Link every ADR from issue #9. | Karl | issue #9 links to this file |
| Read the ADRs and mark them accepted. | Alex, Nooshin, Karl | three names on each accepted status |
| Move `ADR.md` into the repo root (issue #9 asks for it there). | Alex | file in repo root, after acceptance |
