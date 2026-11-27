# _visuals – presentation material for everyone

One place for everything you show: animation, images, slides, dashboard screenshots.

Open the HTML pages through a small local server so images load: `uv run python -m http.server 8503 --directory _visuals`, then http://localhost:8503/info.html
Put new material here, not in personal folders, so the team finds it.

| File | What | Source / how to rebuild |
|---|---|---|
| [animation/storm_impact.gif](animation/storm_impact.gif) | What a solar storm does to Earth (Sun → L1 → Earth), 29 s, 1280×720 | `uv run python _visuals/make_visuals.py animation` (#7) |
| [animation/keyframes/](animation/keyframes/) | the 6 scenes of the GIF as PNG, for slides | same script |
| [animation/STORY.md](animation/STORY.md) | the story text that goes with the GIF | Karl, #7 |
| [project_sketch.png](project_sketch.png) | project sketch: data → model → dashboard | `uv run python _visuals/make_visuals.py sketch` |
| [SolarSentinel.jpg](SolarSentinel.jpg) | project picture | Karl |
| [info.html](info.html) | **information page**: project at a glance, where to find what, searchable glossary (82 terms). Text version: [glossary.md](glossary.md) | edit the HTML directly |
| [presentation.html](presentation.html) | **presentation**, 12 slides in the style of Alex' week 1 deck. Arrow keys, `#5` jumps to slide 5. Slides with a red TODO badge are unfinished | `presentation/` holds cover, background and the replay chart |
| [dashboard_explained.ipynb](dashboard_explained.ipynb) | how the dashboard is built, step by step: best model, live data, features, prediction, replay, which `st.` line makes which part | runs the same functions as the dashboard |
| [glossary.md](glossary.md) | all technical terms as Markdown, same content as the glossary on `info.html` | add new terms in both |
| [make_visuals.py](make_visuals.py) | builds every generated image: sketch, animation + keyframes, replay chart | `uv run python _visuals/make_visuals.py [sketch\|animation\|replay]` |
| [dashboard.py](dashboard.py) | the Streamlit dashboard: only the page layout | `uv run streamlit run _visuals/dashboard.py` |
| [dashboard_logic.py](dashboard_logic.py) | everything the dashboard computes (no Streamlit). Used by `dashboard.py` and the notebook | change the logic here, never twice |

**Dashboard:** `uv run streamlit run _visuals/dashboard.py` (from the repo root). It shows the GIF, the live forecast with the best model from `_models/results.csv`, a replay of past storms and the model comparison.

**Also worth adding here (on GitHub, not copied yet):** `Alex/SolarSentinel_restyled.pdf` (week 1 presentation), `Nooshin/Solar Sentinel_forcasting_plan.pdf`, `Solar Sentinel Live Geomagnetic Storm Forecasting.pdf`.

The originals stay where they are; the files here are copies. If you change the GIF, re-run the script and copy it again.
