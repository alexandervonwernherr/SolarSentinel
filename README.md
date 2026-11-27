# SolarSentinel

Live forecasting of geomagnetic storms (Kp index) from solar wind data.

![project sketch](_visuals/project_sketch.png)

## Goal

| | |
|---|---|
| Problem | The official Kp index is only updated every **3 hours**. |
| Goal | A forecast every **few minutes** from real-time solar wind data. |
| Target | **Kp index** (0–9): how disturbed Earth's magnetic field is. From Kp 5 on it is a storm (G1–G5). |
| Why it matters | Strong storms (Kp 8–9) disturb power grids, satellites, GPS and radio. Operators need a warning. |
| Idea | Satellites at L1 measure the solar wind 30–90 minutes before it reaches Earth. Above all Bz < 0 (magnetic field pointing south) drives storms. |

**Start here:** [00_starter_notebook.ipynb](00_starter_notebook.ipynb) · **Read more:** [info page with glossary](_visuals/info.html) · [presentation](_visuals/presentation.html) · [team decisions (ADR)](ADR.md)

## Background in 5 minutes

**From the Sun to a storm warning**

1. **Sun:** an eruption (CME) or a coronal hole sends out charged particles with a magnetic field.
2. **Space:** they travel ~150 million km, usually 1–3 days.
3. **L1:** satellites ~1.5 million km in front of Earth measure the solar wind **before** it arrives.
4. **Earth:** if the field of the solar wind points south (**Bz < 0**), it connects to Earth's field and energy flows in.
5. **Ground:** magnetometers measure the disturbance → K → Kp → NOAA G-scale.

SolarSentinel works between step 3 and 4: the time the solar wind needs from L1 to Earth.

**Why Bz < 0 is the key.** Earth's field points north on the day side. A solar wind field pointing **south** connects to it like two magnets, and energy flows into the magnetosphere. A fast wind with Bz > 0 often stays harmless; a medium one with strongly negative Bz for hours can become a big storm.

**How Kp is made.** About 13 magnetometer stations measure the largest swing of the magnetic field in a **3-hour window** (K, 0–9); averaged over all stations this is **Kp**. The scale is roughly logarithmic and comes in thirds (`5-` = 4.67, `5o` = 5, `5+` = 5.33). Official publisher: GFZ Potsdam. Finer versions: NOAA's estimated Kp every minute and GFZ's **Hp30** every 30 min.

| Kp | Class (NOAA) | Per 11-year cycle | What happens |
|---|---|---|---|
| 0–4 | G0 | – | no storm |
| 5 | G1 minor | ~900 days | small grid fluctuations, aurora in Scandinavia |
| 6 | G2 moderate | ~360 days | voltage alarms in the north |
| 7 | G3 strong | ~130 days | satellites charge up, GPS errors |
| 8 | G4 severe | ~60 days | grid voltage problems, GPS off for hours |
| 9 | G5 extreme | ~4 days | grid collapse possible, aurora over all of Germany |

Not every "solar storm" is ours: flares cause radio blackouts (R, after ~8 min), fast protons cause radiation storms (S). We forecast **geomagnetic storms (G)** from CMEs and fast solar wind, and those are measured by Kp.

**Storms in our data:** Québec 1989 (Kp 9, solar wind at L1 almost missing), Halloween 2003 (Kp 9, gaps at the peak), Starlink loss 2022 (only Kp 5, 38 satellites lost), Gannon 2024 (Kp 9, best data).

**Keep in mind:** 90 %+ of the time Kp < 5 (imbalanced data); the strongest storms have the biggest data gaps; fast solar wind means less warning time.

Sources: [NOAA Space Weather Scales](https://www.swpc.noaa.gov/noaa-scales-explanation) · [GFZ Kp and Hp30](https://kp.gfz.de) · [NASA OMNI](https://spdf.gsfc.nasa.gov/pub/data/omni) · [USGS, May 2024 storm](https://www.usgs.gov/programs/geomagnetism/science/may-10-2024-magnetic-disturbance) · [Hydro-Québec, March 1989](https://www.hydroquebec.com/learning/notions-de-base/tempete-mars-1989.html)

## Data

Source: NASA OMNI ([spdf.gsfc.nasa.gov/pub/data/omni](https://spdf.gsfc.nasa.gov/pub/data/omni))

| Dataset | Resolution | Period | Key columns |
|---|---|---|---|
| OMNI2 | hourly | since 1963 | `kp`, `dst`, `ap`, `f107`, `sunspot_number` |
| OMNI high-res | 1 minute | since 1981 | `bz_gsm`, `by_gsm`, `b_mag`, `speed`, `density`, `pressure`, `e_field`, `sym_h`, `ae` |

NASA fill values (e.g. `9999.99`) become `NaN` when loading. All columns and feature set v1: [`_data/features.md`](_data/features.md).

## Setup

Requirement: [uv](https://docs.astral.sh/uv/getting-started/installation/). uv downloads Python 3.14 itself if it is missing.

```bash
git clone https://github.com/alexandervonwernherr/SolarSentinel.git
cd SolarSentinel
uv sync                              # builds .venv exactly from uv.lock
uv run nbdime config-git --enable    # once: readable notebook merges
```

| Task | Command |
|---|---|
| Start JupyterLab (kernel `.venv`) | `uv run jupyter lab` |
| Run a script | `uv run python <script>.py` |
| Add a package | `uv add <name>` (notebooks/plots only: `uv add --group dev <name>`) |
| After every `git pull` | `uv sync` |

Rules: never `pip install`; always commit `pyproject.toml` and `uv.lock` together; pull before `uv add`. Common errors and all commands: [uv cheat sheet](_visuals/info.html#uv).

## Usage

1. **Raw data:** download and merge OMNI (several GB, files already downloaded are skipped):

   ```bash
   uv run python update_data.py
   ```

   For single years: put `omni2_<year>.dat` and `omni_min<year>.asc` into `_data/<year>/`.

2. **Clean data** (one Parquet per year, `_data/<year>/omni_<year>_clean.parquet`):

   ```bash
   uv run python _data/clean_omni.py 1989 2003 2022 2024
   uv run python _data/test_clean_omni.py      # self-check
   ```

3. **Models:** one notebook per model in `_models/` (00 baseline, 01 better model, 02 duel, 03 tuned best). Each writes its row to `_models/results.csv`; `_models/compare_models.ipynb` shows the table. Shared code: `_models/helper.py`.

4. **Dashboard** (live forecast with the best model, replay of past storms, model comparison):

   ```bash
   uv run streamlit run dashboard.py
   ```

   How it is built: [`_visuals/dashboard_explained.ipynb`](_visuals/dashboard_explained.ipynb).

Raw data (`omni_raw/`, `omni_all.csv`, `_data/OMNI/`, `_data/<year>/*.asc|*.dat`) and trained models (`_models/*.joblib`) do **not** go into the repo. Cleaned years and the notebooks do (see `.gitignore`).

## Project structure

```
SolarSentinel/
├── README.md, ADR.md              # overview, team decisions
├── update_data.py                 # OMNI download + merge
├── dashboard.py                   # Streamlit dashboard
├── 00_starter_notebook.ipynb      # start here: live data + real storms
├── SolarSentinel.ipynb            # Alex: EDA + first baseline
├── SolarSentinel_cronos.ipynb     # Chronos time-series model
├── SolarSentinel_patchTsT.ipynb   # PatchTST time-series model
├── _data/                         # cleaning pipeline, features.md, cleaned years
├── _models/                       # model notebooks, helper.py, results.csv
├── _visuals/                      # info page + glossary, presentation, images, dashboard logic
├── pyproject.toml, uv.lock        # packages (uv)
├── .python-version                # Python 3.14
├── Alex/  Nooshin/  Karl/         # personal work folders
└── *.pdf, solarsentinel.qea       # plan and architecture
```

## Team

| Name | Role |
|---|---|
| Alex | GitHub, code |
| Karl | Project documentation |
| Nooshin | Science behind it |

## Notebook merge conflicts

```bash
nbdime mergetool
git add <notebook>.ipynb
git commit -m "Resolve notebook merge conflict"
```
