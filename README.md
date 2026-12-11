# SolarSentinel

## Team

| Name | Role |
|---|---|
| Alex | GitHub, real-time data pipeline |
| Karl | project documentation, story, web app design |
| Nooshin | science, models and evaluation |

## Goal

Forecast geomagnetic storms about **one hour ahead**: the **Kp index** (0–9) of the next 3-hour block, from the solar wind
measured at L1, 1.5 million km in front of Earth. From Kp 5 on it is a storm (NOAA G1–G5); strong storms disturb power
grids, satellites, GPS and radio. The official Kp only comes every 3 hours and after the fact.

## Result

| Test 2021–2025 | RMSE of Kp | Warning skill (HSS) |
|---|---|---|
| Persistence ("Kp stays as it is") | 1.133 | 0.380 |
| LightGBM | 0.787 | 0.526 |
| **GRU seed ensemble (our model)** | **0.771** | **0.543** |

32 % smaller error than persistence; holdout 2026: RMSE 0.753. Against NOAA's 3-day forecast: HSS 0.541 vs. 0.214
(same blocks). Source: `Nooshin/app/data/findings/paper_table_test_and_holdout.csv`, `swpc_comparison.csv`.

## Web app

Live: [sunamp.streamlit.app](https://sunamp.streamlit.app) · phone page: `?view=mobile`

```powershell
cd _visuals/web-app
uv run --with-requirements requirements.txt streamlit run streamlit_app.py
```

## Where to find what

| Folder / file | What |
|---|---|
| `Nooshin/01`–`09_*.ipynb` | the pipeline: data → cleaning → targets and features → LightGBM → sequence models → foundation models → final test → app |
| `Nooshin/app/` | Nooshin's web app |
| `_visuals/web-app/` | the web app shown above (built on `Nooshin/app/`) |
| `_visuals/` | info page with glossary, presentations, animation |
| `ADR.md` | all team decisions |
| `_data/`, `_models/`, `Alex/` | first data cleaning and model drafts (KW 48) |

## Setup

Needs [uv](https://docs.astral.sh/uv/getting-started/installation/) (it installs Python 3.14 itself).

```powershell
git clone https://github.com/alexandervonwernherr/SolarSentinel.git
cd SolarSentinel
uv sync
```

Run `uv sync` after every `git pull`. The prepared notebook-03 inputs come from GitHub release `data-v1`;
raw OMNI data (`uv run python update_data.py`, several GB) stay out of the repo.

Data: NASA OMNI, GFZ Potsdam (Kp), NOAA SWPC (real time). Research prototype, not an official space weather forecast.
