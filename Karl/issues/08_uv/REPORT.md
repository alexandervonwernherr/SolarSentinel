# Issue #8 – uv setup check

| | |
|---|---|
| **In one sentence** | `uv sync` works on a fresh clone of `main`. One package, `netCDF4`, is missing. |
| **Why it matters for SolarSentinel** | Everyone builds the same environment with [uv](../../glossary.md). A missing package makes one notebook fail on import. |
| **What Karl must decide / do** | Settle the torch question in [ADR-009](../09_adr/ADR.md) first. Then get `netCDF4` added once (`uv add netCDF4`). Then close #8. |

Date: 2026-11-25. Windows 11, uv 0.13.7, Python 3.14.2.
Test: fresh `git clone` of `main` (commit 82beb4f) into a temp folder. The real repo was not changed.

## Results

| Step | Command | Result |
|---|---|---|
| 1 | `git clone https://github.com/alexandervonwernherr/SolarSentinel.git fresh_clone` | OK |
| 2 | `uv sync --project <clone>` | OK, `.venv` created with Python 3.14.2, dev group included |
| 3 | `uv run --project <clone> python -c "import lightgbm, numpy, pandas, pyarrow, requests, sklearn, streamlit, jupyterlab, matplotlib, missingno, nbdime, seaborn"` | OK, no error |
| 4 | Scan imports of 5 notebooks, `update_data.py`, `Karl/tools/*.py` | 1 package missing: `netCDF4` |
| 5 | `import netCDF4` in the clone | `ModuleNotFoundError` (confirms step 4) |
| 6 | `streamlit.testing.v1.AppTest.from_file("Karl/tools/kp_dashboard.py", default_timeout=60).run()` | OK: 0 exceptions, 0 errors, title "Kp index: geomagnetic storms", 1 metric (internet worked) |

**Simply explained:** AppTest is Streamlit's test mode. It runs the dashboard without a browser.

## Missing packages

| Package | Used in | Command | Why |
|---|---|---|---|
| `netCDF4` | `Nooshin/01_data_overview.ipynb` (4 cells) | `uv add netCDF4` | Reads `.nc` files. Runtime dependency, small wheel. |

Not missing (checked, not imported anywhere): `torch`, `chronos`, `neuralforecast`, `transformers`, `scipy`, `tqdm`, `joblib`, `xgboost`.
`SolarSentinel_patchTsT.ipynb` and `SolarSentinel_cronos.ipynb` have only plotting/pandas imports so far. If they start to use a model library, add it then:

| Future package | Command | Note |
|---|---|---|
| `torch` | `uv add --group ml torch` | Large (CPU ~200 MB, CUDA 2 GB+). Default PyPI wheel on Windows is CPU only. For CUDA, set a PyTorch index in `pyproject.toml` first. Put it in its own group so others can skip it. |
| `chronos-forecasting`, `neuralforecast` | `uv add --group ml chronos-forecasting neuralforecast` | Pull in torch. Check they support Python 3.14 first (may fail to resolve). |

**Local change (not from this test):** the working copy of `pyproject.toml` has an uncommitted line `torch>=2.15.0`. The fresh clone of `main` does not have it. See [ADR-009](../09_adr/ADR.md).

## Recommendation

- uv setup works for a fresh clone. The Streamlit app and all current imports run.
- Run `uv add netCDF4` once. Commit `pyproject.toml` and `uv.lock` together.
- Do not add torch now. Wait until a notebook really needs it.
- Keep issue #8 open until `netCDF4` is added, then close it.

**Risk:** `requires-python >=3.14` is new. Some ML libraries may lack 3.14 wheels later. Test before adding them.
**Not tested:** running the notebooks cell by cell, Linux / macOS, `_data` content.

## Next steps

| Step | Who | Done when |
|---|---|---|
| Decide the local `torch>=2.15.0` line (ADR-009). | Alex, team | line kept, moved or removed |
| Run `uv add netCDF4` once. Commit `pyproject.toml` and `uv.lock` together. | Karl or Nooshin | `netCDF4` in `uv.lock` on `main` |
| Add torch only when a notebook imports it (`uv add --group ml torch`). | whoever needs it | notebook runs with the group installed |
| Close issue #8. | Karl | `netCDF4` in lock, issue closed |
