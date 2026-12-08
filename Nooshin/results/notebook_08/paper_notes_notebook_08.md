# Notebook 08 — app preparation: findings for the paper

Created 2026-12-07T12:09:28+00:00 from the checks and tables of this notebook.

## Operational model
- The best forecast of Notebook 07 (GRU seed ensemble) runs in the app with NumPy only. On all 17,015 test windows
  it reproduces every stored member forecast within 0.002 Kp units (GPU vs CPU rounding); RMSE
  0.77066 (test 2021–2025) and 0.75339 (holdout 2026), equal to Notebook 07.
- Warning: Upper 90% quantile of Kp ≥ 5.15; interval: Conformalized 80%, global (margin +0.0000). Rebuilt rules
  reproduce every Notebook 07 score exactly.

## Real-time operation
- SAITS gap filling cannot run in real time; carry-forward with the same limits changes the RMSE by
  -0.00021 (2021–2025) and +0.00084 (2026), with
  2 and 0 changed warnings.
- Real-time L1 data are shifted to the bow shock nose (ballistic, 15-min median speed).
  Live test 07 December 2026 12:03 UTC: spacecraft SOLAR1 at 1,390,515 km, median delay
  50.9 min; 6 of 7 target blocks of the last 24 h could be forecast.

## Auxiliary indices (descriptive, not pre-registered)
- MSE skill against persistence, test 2021–2025: Hp30 0.516,
  Hp60 0.523, SYM-H
  0.129, AE 0.507;
  AE biased by -60 nT (log-scale training).

## Historic storms (out-of-fold)
- Bastille Day storm, July 2000: max Kp 9.00, out-of-fold (held-out fold 1998-2000), RMSE 1.653, fresh solar wind 88%.
- March 2001 storm: max Kp 8.67, out-of-fold (held-out fold 2001-2003), RMSE 1.385, fresh solar wind 100%.
- Halloween storms, October 2003: max Kp 9.00, out-of-fold (held-out fold 2001-2003), RMSE 2.926, fresh solar wind 41%.
- November 2003 storm: max Kp 8.67, out-of-fold (held-out fold 2001-2003), RMSE 1.175, fresh solar wind 81%.
- November 2004 storms: max Kp 8.67, out-of-fold (held-out fold 2004-2006), RMSE 1.477, fresh solar wind 81%.
- St. Patrick's Day storm, March 2015: max Kp 7.67, out-of-fold (held-out fold 2013-2015), RMSE 1.139, fresh solar wind 44%.
- June 2015 storm: max Kp 8.33, out-of-fold (held-out fold 2013-2015), RMSE 1.535, fresh solar wind 75%.
- September 2017 storm: max Kp 8.33, final model, RMSE 1.651, fresh solar wind 50%.

## Limitations
- Real-time data are not OMNI: no science-quality processing, flat-front ballistic propagation, carry-forward filling.
- Auxiliary-index scores were computed after the final comparison.
- Warnings in the historic training years use thresholds fitted on the same out-of-fold forecasts.
