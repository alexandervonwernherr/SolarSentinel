# Mini roadmap – Hp30 forecast, next 60 min

Goal: predict 2 × Hp30 (t+30, t+60 min) from L1 solar wind. Beat persistence and GFZ.
Details: [roadmap_hp30.md](roadmap_hp30.md) · Issues: [issues/README.md](issues/README.md)

## 0. Team setup
- [ ] 0.1 Team call: Kp or Hp30 (ADR-001), splits, baseline, leakage, threshold ([ADR.md](issues/09_adr/ADR.md), issue #9)
- [ ] 0.2 Milestones + board + issue template (issue #10)
- [ ] 0.3 Packages: `uv add netCDF4`, decide the local `torch` line, close #8 (ADR-009)
- [ ] 0.4 One shared loading module instead of 3 copies (ADR-008)

## 1. Input
- [ ] 1.1 Datasets: GFZ Hp30 archive (definitive), OMNI solar wind (1/5 min)
- [ ] 1.2 Cleaning: 30-min grid, gaps, NaN rules (ADR-007)
- [ ] 1.3 EDA: coverage per year, storm count (Hp30 ≥ 5), lag solar wind → Hp30
- [ ] 1.4 Split: by time, 6 h gaps, test holds May 2024 (ADR-002)
- [ ] 1.5 Features: solar wind windows (30 min, 3 h), Newell term, last Hp30 values
- [ ] 1.6 Leakage check: no future columns in X (allow-list), no test data for early stopping (ADR-004)

## 2. Calculate
- [ ] 2.1 Baseline persistence (issue #11)
- [ ] 2.2 Baseline Newell (issue #1, refit on Hp30)
- [ ] 2.3 Baseline GFZ forecast (only as opponent, never as input)
- [ ] 2.4 Chronos-2 zero-shot with covariates (install first, check Python 3.14)
- [ ] 2.5 PatchTST trained
- [ ] 2.6 Tuning of the best model on validation set only

## 3. Output
- [ ] 3.1 Scores per step (t+30, t+60): MAE, RMSE – all data and storms only
- [ ] 3.2 Storm alert: hit rate, false alarms
- [ ] 3.3 Results table: all models side by side (`_models/results.csv`, issue #11)
- [ ] 3.4 Live run: DSCOVR in → 2 × Hp30 out → compare with GFZ nowcast
- [ ] 3.5 Storm case studies 1989, 2003, 2022, 2024 (issue #12)

## 4. Presentation
- [ ] 4.1 Story: Sun → L1 → Earth, why 60 min (animation #7, `issues/07_animation/storm_impact.gif`)
- [ ] 4.2 Plots: forecast vs. truth for May 2024 storm
- [ ] 4.3 Dashboard / demo (extend `tools/kp_dashboard.py` to Hp30)
- [ ] 4.4 Limits: no CME, 60 min max, preliminary live data, data gaps in big storms
- [ ] 4.5 Slides + README (issue #13)
