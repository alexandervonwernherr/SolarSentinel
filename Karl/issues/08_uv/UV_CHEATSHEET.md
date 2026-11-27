# uv cheat sheet – SolarSentinel

| | |
|---|---|
| **In one sentence** | The commands you need to install, run and change the project with [uv](../../glossary.md). |
| **Why it matters for SolarSentinel** | Everyone must use the same environment. Using `pip` or the wrong Python breaks it. |
| **What Karl must decide / do** | Nothing. Check the table when a new team member asks how to start. |

## Commands

| Task | Command |
|---|---|
| Install uv (Windows) | `winget install --id=astral-sh.uv -e` (or `powershell -c "irm https://astral.sh/uv/install.ps1 \| iex"`) |
| Clone | `git clone https://github.com/alexandervonwernherr/SolarSentinel.git` then `cd SolarSentinel` |
| Install everything (Python + packages) | `uv sync` |
| Run a script | `uv run python update_data.py` |
| Start JupyterLab | `uv run jupyter lab` |
| Start the dashboard | `uv run streamlit run Karl/tools/kp_dashboard.py` |
| Add a package | `uv add <name>` |
| Add to a group (dev tools) | `uv add --group dev <name>` |
| Remove a package | `uv remove <name>` (`--group dev` for a group) |
| After `git pull` | `uv sync` |
| Show installed packages | `uv pip list` |

## Notebook kernel

- **VS Code:** Select Kernel → Python Environments → `.venv` in the repo folder.
- **JupyterLab:** start it with `uv run jupyter lab`. It then uses `.venv`.

## Rules

- Never use `pip install`. Use `uv add`.
- After `uv add`, commit both `pyproject.toml` and `uv.lock`.
- Never commit `.venv/`.
- Pull first, then `uv add`. This avoids `uv.lock` merge conflicts. If it conflicts: take the other side, then run `uv lock`.

## Common errors

| Problem | Cause | Fix |
| --- | --- | --- |
| Wrong packages, or the home `.venv` changes | uv searches upward for `pyproject.toml` (your home folder may have one) | `cd` into the repo, or add `--project <repo path>` |
| `ImportError` for a stdlib module, odd errors | Your file shadows the standard library (`random.py`, `json.py`, `parser.py`) | Rename the file, delete its `__pycache__` |
| `ModuleNotFoundError` in notebook | Wrong kernel | Select the `.venv` kernel, or run `uv sync` |
| Python 3.14 not found | uv downloads it | Run `uv sync` once with internet |
| Package has no 3.14 wheel | Too new Python | Tell the team, do not change `.python-version` alone |

---

## Next steps

| Step | Who | Done when |
| --- | --- | --- |
| Check that the commands still match the setup section in the README. | Karl | no mismatch |
| Add a row to "Common errors" when a new problem shows up in the team. | whoever hits it | row added |
| Re-check the Windows install command when uv is updated. | Karl | command still works |
