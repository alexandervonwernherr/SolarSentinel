# SolarSentinel web app

Live forecast of geomagnetic storms (Kp of the next 3-hour block) from the solar wind at L1, with a what-if lab,
storm replays and the key findings of the project.

- `streamlit_app.py` – entry point; pages in `views/`.
- `core/` – model code (NumPy GRU ensembles, LightGBM, live data, scenarios, charts). No Streamlit code in
  `model.py`, `live.py`, `lgbm.py`.
- `model/`, `data/` – written and checked by `Nooshin/08_app_preparation.ipynb`; every file is listed with its
  SHA-256 checksum in `manifest.json`, which the app verifies at start.

Run locally from this folder: `streamlit run streamlit_app.py`
