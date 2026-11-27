# Models – overview with pros and cons

| | |
|---|---|
| **In one sentence** | Every model the team tries, in one table: who, what it needs, what speaks for and against it, and where it stands. |
| **Why it matters** | Decided KW 48 (Thu 26.11.): one notebook per model, untuned baseline first, same feature set, RMSE as metric (ADR-010, ADR-003, ADR-008). This table is the basis for choosing which model gets tuned. |
| **Who** | Karl writes it, Nooshin reviews it (agreed Thu 26.11.). |

State: KW 48 (Fri 27.11.). Status comes from GitHub issues, the notebooks on `main` and `Karl/issues/01_kp_model/NOTES.md`. Pros and cons are general knowledge about the model types, not measured in this project yet.

## Common rules for every model

- Target and horizon: **not decided yet** (ADR-001, ADR-005, missing issue A). Until then every model uses the same provisional target.
- Same split (ADR-002), same feature set v1 (`features.md` section 6), same gap rule (ADR-007, decision Mon 30.11.).
- Early stopping and tuning only on validation (ADR-004 rule 1). GFZ forecast never as input (rule 8).
- Result row goes into the shared results table (#11) next to persistence. Comparison metric: RMSE.
- Trained models go to `_models/`.

## Overview

| Model | Issue | Owner | Type | Input | Compute | Status KW 48 |
|---|---|---|---|---|---|---|
| Persistence | #11 | Karl | reference: last completed Kp | last Kp block | none | in Karl's Newell notebook. Not in a shared table yet |
| Newell 2008 (physics) | #1 | Nooshin, Karl | formula: solar wind → Kp | V, B, Bz (coupling function) | none | first look done (Karl, Wed 25.11.): beats persistence on 2022 test, RMSE 0.73 vs 0.91. Only 4 years, open questions in NOTES |
| LightGBM | – (missing issue H) | open | gradient boosting on tabular features | window features (30 min + 3 h) | low, CPU | `SolarSentinel.ipynb` (copy: `_models/create_lgbm_model.ipynb`) trains on AE, not Kp, with leakage (ADR-004). Must be rebuilt on the Kp target |
| PatchTST | #5 | Alex | transformer on time-series patches | raw window, multivariate | medium, GPU helps | notebook `SolarSentinel_patchTsT.ipynb`: data cells only, no model yet. "First shot" planned (Thu 26.11.) |
| TFT | #6 | open | transformer with known/unknown inputs | raw window + static / calendar inputs | high | not started |
| Chronos-2 | #14 | Nooshin | pretrained foundation model, zero-shot | raw series | medium; install on Python 3.14 unclear | notebook `SolarSentinel_cronos.ipynb`: data cells only |
| TCN / GRU | #15 | Nooshin | convolution / recurrent sequence models (two-stage pipeline discussed) | raw window | medium | not started on `main`. Nooshin: model check takes about 5 days (Thu 26.11.) |

## Pros and cons

| Model | Pros | Cons |
|---|---|---|
| Persistence | Free, honest, hard to beat for slow Kp changes. Defines "is the model useful at all" | Never warns early. Misses every storm onset |
| Newell 2008 | Physically explainable, no training, works on live NOAA data, already beats persistence | Fixed formula, no memory of the magnetosphere. Storm peaks often fall into data gaps |
| LightGBM | Fast, small, strong on tabular data, shows feature importance, runs on a normal PC | Needs hand-made window features. Sees no long sequence unless features describe it |
| PatchTST | Learns patterns from the raw sequence, good on long windows | Needs much data and GPU time. Harder to explain. Sensitive to gaps |
| TFT | Multiple horizons at once, attention shows which input mattered | Heavy, slow to train, many settings. Overkill for a first round |
| Chronos-2 | Zero-shot: no training needed, quick first number | Not trained on space weather. Univariate by default. Install risk on 3.14 |
| TCN / GRU | Sequence memory, lighter than transformers | Gaps break sequences. Tuning takes time. Hard to explain |

## Lightweight argument (Thu 26.11.)

The team wants a model that is much lighter than the large forecast models and runs on a normal PC. Newell, LightGBM and GRU fit this. TFT does not.

## Open for the team

1. Target and horizon (ADR-001, ADR-005), blocks every row above.
2. Who owns LightGBM and TFT?
3. Which model gets tuned after the baseline round? Proposal: the best RMSE in #11, tie → the lighter one.

## Review

- [ ] Nooshin has read this table and commented.
