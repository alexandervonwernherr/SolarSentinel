# Handover – Hp30 forecast idea (2026-11-26)

| | |
|---|---|
| **In one sentence** | We moved from "predict Kp" to "predict 2 × Hp30 for the next 60 min from L1 solar wind", and GFZ's own Hp30 forecast is the opponent. |
| **State** | Proposal only. Nothing decided, nothing committed, no code written. |
| **Next** | Bring [roadmap_mini.md](roadmap_mini.md) to the team call. Decide Kp vs. Hp30 (ADR-001). |

## What we learned

| Topic | Fact |
|---|---|
| Kp | Measured, not a forecast. Class 0–9 (no unit), one value per 3 h block. From 13 magnetometer stations (nT), each gives a local K, then averaged. Official Kp: GFZ Potsdam. |
| Kp scale | Quasi-logarithmic. Thirds (5-, 5o, 5+). Do not average Kp – use ap (linear). |
| Hp30 / Hp60 | Same 13 stations, 30 / 60 min window, open-ended (> 9 possible). Planetary. Made by GFZ. No Hp90 exists. |
| GFZ nowcast | `https://kp.gfz.de/app/files/Hp30_ap30_nowcast.txt`, last 30 days, CC BY 4.0. One check: newest value ~15–20 min old, file updated before the interval ended → likely preliminary. |
| GFZ forecast | spaceweather.gfz.de shows an Hp30 forecast for ~2–3 days. So a forecast is **not** new. |
| Lead time | L1 → Earth ≈ 30–60 min. Sun → Earth (CME) ≈ 1–3 days. Without CME data our horizon is ~60 min. |
| Kp from Hp30 | Not possible. Kp is tied to fixed 3 h blocks. We stay with Hp30. |

## Decisions in this session (proposals, team must confirm)

1. Target: Hp30 at t+30 and t+60 min. Storm alert = any step ≥ 5.
2. GFZ forecast = baseline (opponent), **never** an input. Reason: success could not be attributed to our model.
3. Models in order: persistence → Newell → GFZ → Chronos-2 zero-shot → PatchTST.
4. Train on definitive Hp30 + OMNI. Live: DSCOVR (must be time-shifted ourselves).

## Files

| File | What |
|---|---|
| [roadmap_mini.md](roadmap_mini.md) | Checklist: 1 Input, 2 Calculate, 3 Output, 4 Presentation |
| [roadmap_hp30.md](roadmap_hp30.md) | Long version: facts, target, data, steps, traps, open questions |

## Open

- [ ] Team: Hp30 instead of Kp, or as second track? (conflicts with ADR-001, decisions #1–3 in `issues/README.md`)
- [ ] Are past GFZ Hp30 forecasts archived? If not, start saving them daily now.
- [ ] How does GFZ make its forecast? What do the red marks in its plot mean?
- [ ] How often is the nowcast file updated, do values change later?
- [ ] Hp30 archive + OMNI: check gaps for the split years.
- [ ] Chronos-2: no Chronos package is installed yet (not in `pyproject.toml`, not imported anywhere). Check Python 3.14 support before `uv add --group ml chronos-forecasting`.
- [x] Link the roadmaps in `issues/README.md`.
- [ ] If Hp30 wins: redo the Newell baseline in `issues/01_kp_model/` – the Newell 2008 coefficients are fitted to **Kp**, not Hp30.
- [ ] Warning time wording: project says 30–90 min, NOAA NESDIS says 15–60 min (DSCOVR). Agree on one.

## Earlier work (session 2026-11-20 – 11-25)

### Repo state

| Topic | State |
|---|---|
| Remote | `alexandervonwernherr/SolarSentinel`, branch `main`. Last pull: `82beb4f` (Nooshin's data review), on top of Karl's `99ae13f`. |
| uv | `pyproject.toml`, `uv.lock`, `.python-version` (3.14) on `main`. `requirements*.txt` deleted. Fresh clone + `uv sync` works ([08_uv/REPORT.md](issues/08_uv/REPORT.md)). |
| Run uv in the right folder | `CAPSTONE/` and the home folder have their own `pyproject.toml`. Run uv inside `SolarSentinel/` or with `--project <path to SolarSentinel>`. |
| Local, not committed | `pyproject.toml` + `uv.lock`: `torch>=2.15.0` added by hand. `SolarSentinel.ipynb`: local changes (not Karl's). All of `issues/`, `handover.md`, both roadmaps. |
| Data | `_data/<year>/` for 1989, 2003, 2022, 2024: raw OMNI2 + minute OMNI + `omni_<year>.parquet` (script `tools/omni_year_to_parquet.py`). `_data/` and `_models/` are git-ignored, only `.gitkeep` is tracked. |
| Folder names | `_data/` and `_models/` with underscore on purpose: the CAPSTONE deny rule blocks `**/data/**` (AI Orchestrator base rule, never loosen it). |
| Dashboard | `uv run streamlit run Karl/tools/kp_dashboard.py` – live NOAA Kp, G-class of today, last 7 days. |

### GitHub issues on Karl

| # | Title | Work in |
|---|---|---|
| 1 | Mathematical model to calculate Kp (with Nooshin) | [issues/01_kp_model](issues/01_kp_model/NOTES.md) – Newell 2008 MAE ≈ 0.57 vs. persistence ≈ 0.68, but a nowcast |
| 7 | Animation of solar storm impact | [issues/07_animation](issues/07_animation/STORY.md) – GIF, 6 scenes |
| 8 | uv venv | [issues/08_uv](issues/08_uv/REPORT.md) – only `netCDF4` missing, then close |
| 9 | ADR: team decisions | [issues/09_adr/ADR.md](issues/09_adr/ADR.md) – 9 proposals, nothing decided |
| 10 | Project management: milestones, board, template | not started |
| 11 | Shared evaluation: persistence + results table | not started (baseline changes if Hp30 wins) |
| 12 | Storm case studies 1989, 2003, 2022, 2024 | not started, data ready in `_data/` |
| 13 | Presentation: storyline and slide deck | not started |

Overview and 17 team-call decisions: [issues/README.md](issues/README.md).

### Findings in the team code (bring to the call)

| Where | Finding |
|---|---|
| `SolarSentinel.ipynb` cell 7 | Target is **AE**, not Kp. Same-minute nowcast. Test set used as `eval_set` for early stopping. `ae_future_mean` / `logae_target` not dropped → model sees the future. R² 0.89 is **not** a forecast. |
| `SolarSentinel.ipynb` cell 8 | Real forecast never run. `log1p` applied twice. Comment says test 2020–2025, code says 2024. |
| All 3 shared notebooks | Same loading code copied 3×. |
| Splits | Notebook 1995–2015 / 2016–2019 / 2024–2025. Plan PDF names no years. |
| Baseline | Notebook: DummyRegressor. Plan: persistence. |
| `Nooshin/01_data_overview.ipynb` | Needs `netCDF4`, missing in `pyproject.toml`. |
| NOAA URLs in issue #1 | `products/solar-wind/*-1-day.json` → 404. New: `json/rtsw/rtsw_mag_1m.json`, `rtsw_wind_1m.json` (L1, not time-shifted). |
| Storm threshold | ADRs: Kp ≥ 5. Physics notebook: Kp ≥ 5-. Pick one (for Hp30 too). |

### Team and working rules

| Rule | |
|---|---|
| Roles | Alex = GitHub, code · Nooshin = science · Karl = documentation, structure |
| Commits | Karl commits and pushes himself (GitHub Desktop). Claude never commits or pushes, never adds itself as co-author. |
| Packages | Only `uv add` / `uv add --group <name>`, never `pip install`. Always commit `uv.lock`. After `git pull`: `uv sync`. |
| Language | Everything in `Karl/` in English. Old German drafts stay in `_temp/`. |
