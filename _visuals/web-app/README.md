# Solar Sentinel

Forecast of geomagnetic storms: the Kp index of the next 3-hour block, about one hour ahead, from the solar wind
measured at the L1 point, 1.5 million km towards the Sun. The web app explains the forecast, tells the story from
the Sun to the power grid, and shows how good the forecast was on five years it never saw.

## Pages

| Group | Page | Question it answers |
|---|---|---|
| Forecast | Now | Is a storm coming in the next three hours? |
| | Aurora map | Can I see the aurora tonight, and where? |
| | Why this forecast | What drives the forecast right now? |
| Story | Sun to Earth | What happens between the Sun and us? (four short clips) |
| | Storm history | How often does this happen, and what did it do? |
| Evidence | Track record | Can I trust the forecast? |
| | Storm replay | Would it have warned in May 2024? |
| | What-if lab | When does solar wind become a storm? |
| Behind it | Method | How was it built? |
| | Data | What data went in? |
| | FAQ | About 100 questions, 7 open, the rest found by keyword |
| (sidebar link) | Everything on one page | Variant B: the six main stops as one scrolling page |

Phones get one compact page automatically (`?view=desktop` opens the full site, `?view=mobile` the phone page).

## Run locally

From this folder (so Streamlit finds `.streamlit/config.toml`):

```powershell
cd _visuals/web-app
uv run --with-requirements requirements.txt streamlit run streamlit_app.py
```

## Deploy (Streamlit Community Cloud)

New app → this repository, branch `main`, main file `streamlit_app.py`, Python 3.14. Community Cloud reads
`requirements.txt`, `packages.txt` (system library for LightGBM) and `.streamlit/config.toml` from the repository
root. Every push to `main` updates the app. `MOBILE_VIEW = False` in `streamlit_app.py` turns the phone page off.

## Folder

| | |
|---|---|
| `streamlit_app.py` | entry point: checks the data files, builds the navigation, picks the phone or full site |
| `modules/` | one file per page |
| `kit/` | design system (`style.css`), page building blocks (`ui.py`), shared live data (`data.py`) |
| `core/` | model code (NumPy GRU ensembles, LightGBM), live data, scenarios, charts |
| `model/`, `data/` | trained models and results, each listed with its SHA-256 checksum in `manifest.json` |
| `assets/` | story clips and guide figures |

## Sources

- Data: NASA OMNI (solar wind 1995–2026), GFZ Potsdam (Kp index), NOAA SWPC (real-time solar wind, 3-day forecast).
- Models, evaluation and the original web app: Nooshin. Real-time data pipeline: Alex. This app: Karl Batke.
- Research prototype, not an official space weather forecast. For official forecasts see
  [NOAA SWPC](https://www.swpc.noaa.gov) and [GFZ](https://kp.gfz.de).
