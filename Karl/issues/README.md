# SolarSentinel – issues (Karl's folder)

| | |
|---|---|
| **In one sentence** | This folder holds the notes, drafts and checks for GitHub issues #1, #7, #8 and #9. |
| **Why it matters for SolarSentinel** | Each issue has its own folder. Each folder says what was checked, and what the team must decide. |
| **What Karl must decide / do** | Take the next action per issue below. Bring the decisions list to the team call. |

## Index

| Issue | Folder | What is in it | Status | Karl's next action |
|---|---|---|---|---|
| #1 Physics baseline: Kp from solar wind | [01_kp_model](01_kp_model/NOTES.md) | Newell 2008 formula vs. persistence on 4 years. Notebook `01_kp_physics_baseline.ipynb`. Draft comment for Alex. | Draft, first look (2026-11-25) | Review the draft comment and post it. Ask Nooshin the open questions. |
| #7 Animation: what a solar storm does to Earth | [07_animation](07_animation/STORY.md) | GIF (29 s), 6 key frames, story text, sources. | Animation made. Review open. | Watch the GIF. Note unclear scenes. Note the scene 3 label overlap. |
| #8 uv setup check | [08_uv](08_uv/REPORT.md) | Fresh-clone test, missing `netCDF4`, uv cheat sheet, comment for GitHub. | Open until `netCDF4` is added | Settle the torch line (ADR-009). Get `netCDF4` added. Then close #8. |
| #9 Architecture decisions (ADR) | [09_adr](09_adr/ADR.md) | 9 proposed rules. Evidence in `09_adr/NOTES.md`. | Draft. Nothing decided. | Bring to the team call. Confirm the split years with Nooshin. |

**Missing issues (2026-11-26):** 18 proposals for work without a GitHub issue yet → [missing_issues.md](missing_issues.md).

**Team meetings KW 48 (Wed 25.11., Thu 26.11.):** first decisions are in [09_adr/ADR.md](09_adr/ADR.md) (RMSE, GFZ never input, same feature set, ADR-010). New missing issues S–U in [missing_issues.md](missing_issues.md). Model table: [models_overview.md](../models_overview.md) (Nooshin reviews). Feature set v1: [features.md section 6](../features.md), code list `tools/features_v1.py`.

**Monday 30.11. (KW 49):** data cleaning together with Alex (#17) and the decision on large gaps (S, ADR-007).

**Monday 30.11. with Alex – clean up the model notebooks (`_models/`):**
- Goal: every model notebook follows the template (project table, load, split, 3× EDA, features, goal, model, `save_result`) and uses `_models/helper.py`.
- Tasks:
  - `_models/_raw/SolarSentinel_lgbm_orig.ipynb` (full copy of `SolarSentinel.ipynb`, incl. 15 uncommitted local lines of unknown author): AE target and leakage (ADR-004) → keep only what is useful for `01_lightgbm_model.ipynb`.
  - `_models/_raw/kp_physics_baseline_orig.ipynb` (Karl's Newell notebook): refits (N08 refit, log Newell, VBs) and the live NOAA check → move into `00_newell_model.ipynb` if wanted.
  - Clean the full OMNI history 1995–2025 into `_data/<year>/omni_<year>_clean.parquet` (#17, #18), then switch `TRAIN_YEARS` / `TEST_YEARS` in `helper.py` to ADR-002 and add a validation period.
  - Delete `_models/_raw/` when nothing is missing.
- Input → Output: `_models/_raw/*` + full OMNI → clean template notebooks, `results.csv` on the real split
- Done when: all 00/01 notebooks run end to end on 1995–2025, `_raw/` is gone, `results.csv` has persistence, Newell and LightGBM on the ADR-002 split.
- Depends on: #17, #18, S (gap rule)

**New proposal (2026-11-26):** Hp30 instead of Kp → [roadmap_mini.md](../roadmap_mini.md), [roadmap_hp30.md](../roadmap_hp30.md), [handover.md](../handover.md). It touches decisions 1–3 below.

## How to read this folder

1. Start with the [glossary](../glossary.md). It explains the technical terms.
2. Open an issue folder. The first box table gives the one-sentence summary.
3. Read the decisions list below. Then open the ADR for each decision.
4. File names:
   - `NOTES.md` = evidence and checks.
   - `REPORT.md` = result of a test.
   - `issue_comment.md` = text to paste into GitHub (only the block under "Comment").
   - `ADR.md` = decisions, one section each.
5. Numbers come from saved notebook outputs and from checks on the repo. No data files are in this folder.

## Decisions for the team call

| # | Decision | Where it is written | Who decides |
|---|---|---|---|
| 1 | Target: official Kp of the block containing issue time + 1 h. Storm alert = predicted Kp ≥ 5. | ADR-001 | Nooshin, team |
| 2 | Target type: 3-hour block or hourly running Kp. | 01 NOTES Q1, 01 notebook section 10 | Nooshin |
| 3 | Lead time: main score at 60 min before block start. | ADR-005 | Nooshin |
| 4 | Leakage rules 1–7. Show the old R² 0.89 as "not a forecast". | ADR-004 | Whole team |
| 5 | Split years: plan 1995–2015 / 2016–2020 / 2021–2025 with 6 h gaps. The years come from issue #9, not from the plan PDF. Confirm with Nooshin. | ADR-002 | Alex, Nooshin |
| 6 | Baseline: persistence as the one reference. Publication delay. | ADR-003, 09 NOTES Q3 | Nooshin. Alex builds it. |
| 7 | Inputs: 30 min + 3 h windows. Start year 1995. | ADR-006 | Nooshin, Alex |
| 8 | NaN: coverage thresholds 50 % (30 min) and 70 % (3 h). | ADR-007 | Alex |
| 9 | One shared loading and feature module. | ADR-008 | Alex |
| 10 | Packages: `netCDF4` to main dependencies. `torch` in its own `ml` group, later. Keep, move or remove the local `torch>=2.15.0` line. | ADR-009, 08 REPORT | Alex. Karl or Nooshin adds `netCDF4`. |
| 11 | **Warning time, agree on one wording.** Project says 30–90 min. NOAA NESDIS says 15–60 min for DSCOVR. | 07 STORY, glossary | Team |
| 12 | Kp source: OMNI2 hourly `kp` or GFZ definitive Kp. Which one do we cite? | ADR-001, 09 NOTES Q2 | Nooshin |
| 13 | AE: keep as an experiment or drop it. | ADR-001, 09 NOTES Q4 | Team |
| 14 | **Storm threshold, agree on one value.** The ADRs use Kp ≥ 5. The physics notebook uses Kp ≥ 5- (4.67). | ADR-001, 01 NOTES Q2 | Nooshin |
| 15 | Physics baseline gaps: drop blocks with < 50 % data, or interpolate short gaps first. | 01 NOTES Q3 | Nooshin |
| 16 | Training years: convert OMNI 1995–2025 now, for enough storms in a refit. | 01 NOTES Q5, 01 notebook section 10 | Nooshin, Karl |
| 17 | Newell terms as LightGBM features (block mean, max, last hour)? | 01 NOTES Q4 | Nooshin |

---

## Next steps

| Step | Who | Done when |
|---|---|---|
| Read the index and the decisions list. | Karl | done |
| Post the issue #1 comment after review. | Karl | comment on GitHub |
| Ask Nooshin about the split years and the storm threshold. | Karl | answers written in the ADR files |
| Settle the torch line and `netCDF4`, then close #8. | Alex, Karl | #8 closed |
| Bring the decisions list to the team call. | Karl | every decision has a status |
