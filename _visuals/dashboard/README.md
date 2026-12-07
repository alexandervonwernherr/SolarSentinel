# Dashboard

Live Kp forecast for the 3-hour block that starts about one hour from now.

```powershell
uv run streamlit run _visuals/dashboard/app.py
```

Run it from the repo root. The browser opens at `http://localhost:8501`.

| File | What it does |
|---|---|
| `app.py` | draws the page, nothing else |
| `model.py` | everything that computes: GRU ensemble, LightGBM, NOAA live data, ring buffer, self-checks |
| `.streamlit/config.toml` | colours (light and dark; switch in the ⋮ menu → Settings) |
| `live_buffer.parquet` | recorded live minutes; created on first start, not in git |

## Tabs

- **Live:** forecast with 80% interval, storm probability and warning, LightGBM next to it, Kp history, Bz and speed.
- **What if?:** set Bz, By, density and speed and see the GRU forecast.
- **Replay:** both models on any period 2021 – Oct 2026 (default: the storm of May 2024).
- **Data:** the recorded live minutes and a short "how it works".

## Live recording – the gap

The Live tab redraws itself every 60 s and saves the newest NOAA minutes to `live_buffer.parquet`.
**That only happens while the page is open in a browser.** Close it, and nothing is saved; the Live tab shows
the newest saved minute and the longest gap of the last 24 h, so a gap is visible.
NOAA keeps only about the last day, so a shorter gap is filled on the next start.

To record without a browser, for example overnight:

```powershell
uv run python _visuals/dashboard/model.py --record
```

## Checks

```powershell
uv run python _visuals/dashboard/model.py
```

It checks the time shift, the ring buffer, and that both models give the test scores of notebook 07:
GRU RMSE 0.7704 and LightGBM 0.7871.

**Needs:** the Notebook 03 files from release `data-v1` in `Nooshin/results/notebook_03/`. They are used for the
Replay tab and the checks; the Live tab works without them.
