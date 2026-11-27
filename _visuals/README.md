# _visuals – presentation material for everyone

One place for everything you show: animation, images, slides, dashboard screenshots.
Put new material here, not in personal folders, so the team finds it.

| File | What | Source / how to rebuild |
|---|---|---|
| [animation/storm_impact.gif](animation/storm_impact.gif) | What a solar storm does to Earth (Sun → L1 → Earth), 29 s, 1280×720 | `uv run python Karl/issues/07_animation/tools/make_storm_animation.py` (#7) |
| [animation/keyframes/](animation/keyframes/) | the 6 scenes of the GIF as PNG, for slides | same script |
| [animation/STORY.md](animation/STORY.md) | the story text that goes with the GIF | Karl, #7 |
| [project_sketch.png](project_sketch.png) | project sketch: data → model → dashboard | `Karl/tools/make_project_sketch.py` |
| [SolarSentinel.jpg](SolarSentinel.jpg) | project picture | Karl |
| [dashboard_explained.ipynb](dashboard_explained.ipynb) | how the dashboard is built, step by step: best model, live data, features, prediction, replay, which `st.` line makes which part | runs the same functions as the dashboard |
| [dashboard_logic.py](dashboard_logic.py) | everything the dashboard computes (no Streamlit). Used by `dashboard.py` and the notebook | change the logic here, never twice |

**Dashboard:** `uv run streamlit run dashboard.py` (repo root). It shows the GIF, the live forecast with the best model from `_models/results.csv`, a replay of past storms and the model comparison.

**Also worth adding here (on GitHub, not copied yet):** `Alex/SolarSentinel_restyled.pdf` (week 1 presentation), `Nooshin/Solar Sentinel_forcasting_plan.pdf`, `Solar Sentinel Live Geomagnetic Storm Forecasting.pdf`.

The originals stay where they are; the files here are copies. If you change the GIF, re-run the script and copy it again.
