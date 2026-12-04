# Notebook 07 — final test comparison: findings for the paper

Created 2026-12-04T11:56:49+00:00 from the tables in `results/notebook_07/tables/`. Every number below is read from
those tables.

## Design
- Pre-registered evaluation protocol (SHA-256 `295466264894aff581ca164b79b4d967fdfd2f36348ba6f35d837f8d07b9fabb`), written before any test score and unchanged at
  the end of the notebook.
- Test 2021–2025 (14,606 forecasts, primary) and holdout 2026 (secondary). All test labels equal the
  GFZ definitive Kp.
- Paired moving-block bootstrap: 216 forecasts per block, 2,000
  resamples, seed 43.

## Main results (test 2021–2025)
- Best forecast: GRU seed ensemble, RMSE 0.7707; LightGBM 0.7870;
  persistence 1.1326. Holdout 2026: GRU seed ensemble 0.7534.
- H1 (GRU − LightGBM, RMSE): -0.0101 [-0.0143, -0.0057] — forecast significantly better.
- H2 (GRU − LightGBM, HSS): +0.0114 [-0.0055, +0.0310] — no significant difference.
- H3 (GRU − persistence, RMSE): -0.3557 [-0.3727, -0.3413] — forecast significantly better.
- H4 (TabPFN-2 − LightGBM, RMSE): +0.0138 [+0.0100, +0.0181] — forecast significantly worse.
- The errors of all trained models are highly correlated (Section 4c): the remaining error is set by the inputs
  (L1 solar-wind lead time), not by the model architecture.

## Storm events (Section 7)
- 293 storm events (Kp ≥ 5−). GRU seed ensemble detects 59.4%
  with 68 false-alarm episodes; LightGBM
  60.4% with 83.
- Every forecast detects all G4–G5 events; the differences lie in weak G1 events.

## Case studies (Section 8)
- All trained models underestimate the peak of the four strongest storms; the observed peak lies above the GRU
  ensemble's 90% quantile in 3 of 4 storms.
- Storm onsets are warned 3–6 h late: the driving southward field is not yet in the solar wind seen at issue time.

## Hp30 early warning at an equal warning budget (Section 9)
- Onsets warned in time: Kp warning 34.5%, Hp30 warning 37.2%
  (difference +2.7%, 95% interval -0.3% to +5.8%;
  McNemar p = 0.13), at the cost of more false-alarm episodes
  (68 → 87).

## Operational input: GFZ nowcast instead of definitive Kp (Section 10)
- Nowcast equals definitive Kp in 61.7% of the test forecasts.
- LightGBM RMSE change +0.0004 [-0.0005, +0.0013];
  persistence RMSE change +0.0071 [+0.0029, +0.0106].
  The results carry over to real-time operation.

## Operational NOAA SWPC 3-day forecast (Section 11)
- 8,037 common blocks 2022–2025; SWPC lead 2.5–11.5 h, ours about 1 h.
- RMSE: SWPC 1.4793 (bias +0.483),
  persistence 1.1475, LightGBM 0.8002, GRU seed ensemble 0.7834.
- HSS: SWPC 0.214, GRU seed ensemble 0.541
  (difference +0.327 [+0.273, +0.384]).
- Caveat: the lead times differ; SWPC is a 3-day human forecast, ours a 1-hour solar-wind forecast. Even at its
  shortest lead (≤ 2.5 h) SWPC stays below persistence.

## Limitations
- GFZ Kp forecasts are not archived and could not be scored.
- Sequence and foundation models were not re-run with nowcast input.
- Results depend on the L1 lead time; the first hours of sudden-commencement storms cannot be warned in advance.
