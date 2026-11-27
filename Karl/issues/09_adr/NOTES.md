# Notes for issue #9 (ADR draft)

| | |
|---|---|
| **In one sentence** | Read-only check of the plan, the proposal, the repo and the notebooks. This file holds the evidence for each ADR in `ADR.md`. |
| **Why it matters for SolarSentinel** | Each ADR points here. The numbers come from saved notebook outputs, not from a new run. |
| **What Karl must decide / do** | Check the open questions below with Nooshin and Alex before the team call. |

Date: 2026-11-25. Read-only check. No other file in the repo was changed.

Cell numbers = 0-based index in the `.ipynb` JSON. [n] = position counted from 1.

## What I checked

| Source | What I looked at | Main finding |
| --- | --- | --- |
| GitHub issue #9 | full text | the "plan" split years (2016–2020, 2021–2025) come from the issue, not from the PDF |
| `Nooshin/Solar Sentinel_forcasting_plan.pdf` | all 9 pages | target = Kp of block containing issue + 1 h (sec. 1–2). Persistence baseline (sec. 8). Leakage list (sec. 6). One issue time per block for the main score (sec. 9.2). **No year numbers for splits** (sec. 9.1). |
| `Solar Sentinel Live Geomagnetic Storm Forecasting.pdf` | all 3 pages | same target and baseline. "Only last completed Kp block as input". Kp ≥ 5 alert. Threshold tuned on validation only. |
| `SolarSentinel.ipynb` (working copy, has local changes vs HEAD) | cells 0–9, saved outputs, exec counts | see the table below |
| `SolarSentinel_patchTsT.ipynb` | cells 0–5 | cells 1–4 identical to main notebook. Cell 5 empty. No model yet. |
| `SolarSentinel_cronos.ipynb` | cells 0–4 | cells 1–4 identical to main notebook. No model yet. |
| `Nooshin/01_data_overview.ipynb` | cell count and imports (verified by orchestrator, 2026-11-25) | **151 cells**. Imports `netCDF4` (4 cells use it). **Correction:** an earlier version of this note called it empty. That was wrong. |
| `update_data.py` | whole file | fill values → NaN. Hourly OMNI2 Kp merged onto minutes with `merge_asof(backward, tolerance=1h)`. |
| `README.md` | whole file | says target is Kp. Says the notebook trains "DummyRegressor vs. LightGBM". |
| Reference ADR | `CHALLENGES/09_01-ds-ml-project/ADR.md` | structure copied (index table + one section per ADR) |
| `pyproject.toml` | one grep for `torch` (orchestrator, 2026-11-25) | local, uncommitted line `torch>=2.15.0`. Not made by the agents. |

## `SolarSentinel.ipynb` – verified findings

| Cell | Exec count | Finding | Verified? |
| --- | --- | --- | --- |
| 2 [3] | 43 | loads `omni_all.csv` from 1995, writes `omni_1995.parquet`. Output: 16,738,594 rows × 21 cols, last data 2026-10-29 00:33. B field 15,567,549 valid, speed 13,300,082 valid. | yes |
| 3–4 [4–5] | 44–45 | `b_sum`, 1-minute `diff` slopes. `ae_future_mean` = mean AE over (t, t+30 min] (`rolling(30).mean().shift(-30)`, 80 % min_periods). `logae_target` = log1p of it. | yes |
| 7 [8] | 47 | target `y = ae` at the **same minute** → nowcast | yes |
| 7 [8] | 47 | `eval_set=[(X_test, y_test)]` + `early_stopping(100)` → test set used for early stopping (best iteration 501) | yes |
| 7 [8] | 47 | drop-list does **not** remove `ae_future_mean`, `logae_target`. Future AE is a feature (cell 4 ran before, exec 45). | yes (new; not in the known list) |
| 7 [8] | 47 | split = first 80 % rows / last 20 % rows. No validation set. | yes |
| 7 [8] | 47 | output: MAE 38.81, RMSE 70.80, **R² 0.8904**, std of y_test 213.53 | yes |
| 8 [9] | none | `y = np.log1p(d["logae_target"])` → **log1p applied twice** (cell 4 already applied it) | yes |
| 8 [9] | none | splits: train 1995–2015, val 2016-01-09–2019, test 2024-01-09–2025. Comment says "test: 2020-2025". | yes |
| 8 [9] | none | "wrapped in a string, never run". The **saved output** is the repr of a string containing the DummyRegressor / LightGBM code, so at the last run that code was a string. In the **current source** (working copy and HEAD) there are no `"""` quotes any more, and the cell has no exec count. So the real forecast was never run with results. The source is now un-wrapped but still not executed. | partly, nuance |
| 1–4 [2–5] | – | copied 1:1 into `SolarSentinel_patchTsT.ipynb` and `SolarSentinel_cronos.ipynb` (3 copies) | yes |

## Small side findings (not ADRs)

- `update_data.py`: the second block `RAW = Path("omni_raw")` is indented inside the download `for` loop. Imports are duplicated. It works, but looks like two scripts pasted together. Owner: Alex.
- `update_data.py` comment says OMNI2 `kp10` "27 = 2+". In OMNI2 coding, Kp × 10 uses 0, 3, 7, 10, 13 … (3 = 0+, 7 = 1−). So 27 should be 3−. Dividing by 10 gives 2.7, which is fine as a number, but the comment may be wrong. Owner: Nooshin.
- `SolarSentinel.ipynb` cell 7 [8] imports `roc_auc_score`, `f1_score`, `accuracy_score` but does not use them.

## Open questions

1. Where do the "plan" split years (2016–2020 / 2021–2025) come from? Not in the plan PDF. Ask Nooshin.
2. Kp source: OMNI2 `kp` (hourly copy) vs GFZ definitive Kp. Same values? Which version do we cite?
3. Publication delay of Kp for the persistence input: assume a fixed delay (e.g. 0 h for definitive data, or the NOAA near-real-time delay live)?
4. Should AE stay as an experiment (e.g. secondary target) or be dropped?
5. Coverage thresholds for skipping a forecast (50 % / 70 % in ADR-007) are a first guess. They need a coverage check per year.
6. Issue #9 wants `ADR.md` in the repo root. This draft is in `Karl/issues/09_adr/`. Move after the call?
7. Which uv group for `netCDF4`, and who owns the local `torch>=2.15.0` line? (ADR-009)
8. Warning-time wording: 30–90 min (project) vs 15–60 min (NOAA NESDIS, DSCOVR). Agree on one wording. (See `../07_animation/STORY.md`.)

## Not checked

- No data was loaded or run (no `data/` or `.env` read). Numbers come from saved notebook outputs.
- `Alex/01_start.ipynb`, `Nooshin/01_start.ipynb`, `Karl/00_project_explained.ipynb` not read (small start notebooks, not in the evidence list).
- Solar-cycle statements (cycle 24 minimum ~2019, cycle 25 maximum ~2024–2025, May 2024 G5) are general knowledge, not from the repo.
- Whether the local `torch` line is uncommitted: taken from the orchestrator. Not checked with git by me.

---

## Next steps

| Step | Who | Done when |
| --- | --- | --- |
| Ask Nooshin where the plan split years come from (open question 1). | Karl | Nooshin answers in writing |
| Check the Kp source: OMNI2 `kp` vs GFZ definitive Kp (question 2). | Nooshin | version named in ADR-001 |
| Decide the publication delay for persistence (question 3). | Nooshin | delay written in ADR-003 |
| Decide whether AE stays as an experiment (question 4). | Team | yes or no in ADR-001 |
| Run the coverage check per year (question 5). | Alex | coverage table per year exists |
| Check the `kp10` comment in `update_data.py` (27 = 2+ or 3−). | Nooshin | comment confirmed or corrected |
| Tidy `update_data.py` (duplicate imports, indented `RAW` line). | Alex | script runs, same output |
| Remove the unused imports in `SolarSentinel.ipynb` cell 7 [8]. | Alex | import line removed |
| Decide the uv group for `netCDF4` and the local `torch` line (question 7). | Alex, team | ADR-009 status set |
| Agree one warning-time wording (question 8). | Team | same wording in all files |
