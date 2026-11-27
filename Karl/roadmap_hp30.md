# Roadmap – Hp30 forecast for the next hour (DRAFT)

| | |
|---|---|
| **In one sentence** | Predict the next two Hp30 values (the next 60 minutes) from L1 solar wind, with Chronos-2 and PatchTST. |
| **Why it matters for SolarSentinel** | GFZ already publishes a multi-day Hp30 forecast (spaceweather.gfz.de). Our question: can a 1-hour model from live L1 data beat it for the next hour? |
| **What Karl must decide / do** | Bring this to the team call. It changes the target in ADR-001 (Kp → Hp30). Nothing is decided yet. |

State: 2026-11-25, proposal only. Terms: [glossary](glossary.md).

## Facts this plan rests on

| Fact | Consequence |
|---|---|
| Hp30 = same 13 stations as Kp, 30-min window, open-ended (can go above 9). Made by GFZ Potsdam. | Same physics as Kp, 6× finer in time. |
| GFZ publishes Hp30 almost live. One check on 2026-11-25: the newest value was ~15–20 min old. | Live demo is possible. Update rhythm not yet checked. |
| GFZ publishes an Hp30 **forecast** for ~2–3 days (spaceweather.gfz.de, seen 2026-11-25). NOAA: Kp only, 3-day, 3-hour blocks. | GFZ forecast = the baseline to beat, not a gap we fill. |
| L1 (DSCOVR) is ~1.5 million km away. Solar wind needs **~30–60 min** from L1 to Earth (fast wind ~30, slow ~60). | Real warning time is about one hour. The 1–3 days are Sun → Earth (CME), not L1 → Earth. |
| Kp cannot be built from two Hp30 values. Kp is defined on fixed 3-hour blocks. | We stay with Hp30. No "Kp" from our model. |

## Target

At issue time `t` (on a 30-min boundary) predict:

- **Step 1:** Hp30 of `[t, t+30 min)`
- **Step 2:** Hp30 of `[t+30, t+60 min)`
- **Storm alert (derived):** any step ≥ 5. Threshold to align with decision #14.

Step 2 is only partly covered by L1 lead time when the wind is fast. Score both steps separately.

## Data

| Use | Source | Note |
|---|---|---|
| Target (training) | GFZ Hp30 archive, definitive values, from 1985 | Not the nowcast file, its values are preliminary. |
| Input (training) | NASA OMNI, 1-min or 5-min solar wind | Already time-shifted to Earth's bow shock. |
| Input (live) | NOAA DSCOVR real-time solar wind | **Not** time-shifted. We must shift it ourselves, like OMNI does. |
| Target (live check) | GFZ `Hp30_ap30_nowcast.txt` | CC BY 4.0, cite GFZ. |

### What we already have (checked 2026-11-25)

| Item | State | Consequence for Hp30 |
|---|---|---|
| `_data/<year>/omni_<year>.parquet` (1989, 2003, 2022, 2024) | Minute OMNI + hourly OMNI2 (`kp`, `dst`, `ap`), float32. Script: `tools/omni_year_to_parquet.py`. | Hp30 is **not** in OMNI. Needs its own loader + join on the 30-min grid. |
| Solar wind coverage per year (speed) | 1989: 19 % · 2003: 88 % · 2022: 77 % · 2024: 69 % | Peaks of March 1989 and 29–31 Oct 2003 fall into gaps. Do not use 1989 for scores. |
| NOAA live solar wind | Old `products/solar-wind/*-1-day.json` → **404**. New: `services.swpc.noaa.gov/json/rtsw/rtsw_mag_1m.json` + `rtsw_wind_1m.json`. 1-min, last 24 h, ~2–4 min old. | Rows for 3 spacecraft (SOLAR1, ACE, IMAP): keep only `active = true`. Values at L1, not shifted. |
| Newell 2008 baseline ([issues/01_kp_model](issues/01_kp_model/NOTES.md)) | On Kp, 4 years: MAE 0.55–0.59 vs. persistence 0.66–0.71. A nowcast. | Coefficients are fitted to Kp. Refit on Hp30, and shift the target to make it a real forecast. |
| Packages | No Chronos, PatchTST or torch package in `main`. A local, uncommitted `torch>=2.15.0` exists. | `uv add --group ml ...` after a Python 3.14 check (ADR-009). |

## Steps

| # | Step | Done when |
|---|---|---|
| 1 | Load Hp30 archive + OMNI, put both on a 30-min grid. Check gaps. | Table of coverage per year. |
| 2 | Split by time (align with ADR-002 years, 6 h gaps). Test set holds May 2024 (Gannon storm). | Split fixed in ADR. |
| 3 | **Persistence baseline:** next Hp30 = last known Hp30 (respect the GFZ publication delay). | Error per step, all data and storms only. |
| 4 | **Newell physics baseline** from issue #1, refit on Hp30. | Same table as step 3. |
| 4b | **GFZ Hp30 forecast** as baseline. Find out if past forecasts are archived. If not, collect them live from now on. | GFZ error per step on the same hours. |
| 5 | **Chronos-2 zero-shot** with solar wind as covariates. Check our installed version supports covariates. | Beats persistence or not. |
| 6 | **PatchTST** trained on the same split. | Beats Chronos-2 or not. |
| 7 | Scores: MAE/RMSE per step, all data vs. Hp30 ≥ 5 only. Alert: hit rate and false alarms. | One results table. |
| 8 | Live demo: DSCOVR in → two Hp30 values out → compare with GFZ nowcast 30/60 min later. | Runs for one day without error. |

## Traps

- **Storms are rare.** A model that always says "quiet" has a good average error. Always show storm-only scores.
- **Leakage.** Split by time, never at random. Only use data that was public at `t` (ADR-004).
- **Train/live mismatch.** OMNI is shifted to Earth, DSCOVR live is not.
- **Preliminary vs. definitive Hp30.** Train on definitive, accept that live checks use preliminary values.
- **Seen before in our own code** (`SolarSentinel.ipynb`, cell 7–8): test set used for early stopping, future target column (`ae_future_mean`) left in X, `log1p` applied twice. Build X from an allow-list, check it once per model.
- **Gaps in the big storms.** The hours that matter most have the least solar wind data. Report coverage next to every storm score.
- **Warning time wording.** Project says 30–90 min, NOAA NESDIS says 15–60 min for DSCOVR. Use one number in slides and README.

## Open questions for the team

1. Switch the target from Kp (ADR-001) to Hp30? Or run Hp30 as a second track?
2. Storm threshold for Hp30: 5, or 4.67 like the physics notebook?
3. How is the GFZ forecast made (inputs, model, update rhythm)? What do the red marks in its plot mean? Are old forecasts archived?
4. How often does GFZ update the nowcast file, and do values change later?
5. Split years: the plan PDF names none. Which years for train / validation / test, and does Hp30 (from 1985) change them?
6. Who builds the Hp30 loader and the shared module (ADR-008) – Alex?

## Link to the GitHub issues

| Step here | Issue |
|---|---|
| Team decisions (target, split, threshold) | #9 ADR |
| Plan, milestones, owners | #10 |
| Steps 3, 4b, 7 (baselines + results table) | #11 |
| Step 4 (Newell) | #1 |
| Storm plots (May 2024 and older storms) | #12 |
| Story, animation, slides | #7, #13 |
