# Issue #8 – comment for GitHub

| | |
|---|---|
| **In one sentence** | This file holds the short comment for issue #8. Only the block under "Comment" is pasted into GitHub. |
| **Why it matters for SolarSentinel** | It tells the team what is missing before the uv setup is complete. |
| **What Karl must decide / do** | Check the comment, then post it on issue #8. Make sure the torch question (ADR-009) is answered first. |

## Comment

> uv setup works on a fresh clone of `main` (Windows, uv 0.13.7, Python 3.14.2). All declared packages import. The Streamlit dashboard runs.
>
> One package is missing: `netCDF4`, used in `Nooshin/01_data_overview.ipynb`.
> Fix: `uv add netCDF4`, then commit `pyproject.toml` and `uv.lock`.
>
> Note: the working copy of `pyproject.toml` has an uncommitted `torch` line. Decide on it before committing.
>
> torch, chronos and neuralforecast are not imported anywhere yet. Not added. Later: `uv add --group ml torch`.
>
> Keeping this open until `netCDF4` is in `uv.lock`.

---

## Next steps

| Step | Who | Done when |
| --- | --- | --- |
| Post the comment above on issue #8. | Karl | comment visible on GitHub |
| Settle the torch line (ADR-009). | Alex, team | line kept, moved or removed |
| Close issue #8 after `netCDF4` is in `uv.lock`. | Karl | issue closed |
