# _visuals – presentation material for everyone

One place for everything you show: animation, images, slides, dashboard screenshots.

Open the HTML pages through a small local server so images load: `uv run python -m http.server 8503 --directory _visuals`, then http://localhost:8503/info.html
Put new material here, not in personal folders, so the team finds it.

| File | What | Source / how to rebuild |
|---|---|---|
| [animation/storm_impact.gif](animation/storm_impact.gif) | What a solar storm does to Earth (Sun → L1 → Earth), dark deck style, ~29 s, 1280×720, 12 fps. Also cut for the slides: [part 1](animation/storm_part1_sun_to_earth.gif) (scenes 1–3, Sun → L1, ~13 s) and [part 2](animation/storm_part2_on_earth.gif) (scenes 4–6, on Earth, ~16 s) | `uv run python _visuals/make_visuals.py animation` (#7) |
| [animation/keyframes/](animation/keyframes/) | the 6 scenes of the GIF as PNG, for slides | same script |
| [animation/STORY.md](animation/STORY.md) | the story text that goes with the GIF | Karl, #7 |
| [project_sketch.png](project_sketch.png) | project sketch: data → model → dashboard | `uv run python _visuals/make_visuals.py sketch` |
| [SolarSentinel.jpg](SolarSentinel.jpg) | project picture | Karl |
| [info.html](info.html) | **information page**: project at a glance, where to find what, searchable glossary (82 terms). Text version: [glossary.md](glossary.md) | edit the HTML directly |
| [presentation.html](presentation.html) | **midterm presentation** (02.12.), 40 slides: 1–17 are presented (physics → use cases → project → A data → next steps, decisions, questions), then outlook B/C and backup. Arrow keys or click, `#5` jumps to slide 5, `N` shows the speaker notes, `?static` turns off motion. PowerPoint copy: `Karl/SolarSentinel_Week3_Midterm.pptx` (one picture per slide plus speaker notes) | exported from the Claude Slides deck; images in `presentation/` (cover, background, `dark/` figures, `solar_cycle_kp.png`, `solar1_vs_omni.png`) and `animation/` |
| [dashboard_explained.ipynb](dashboard_explained.ipynb) | how the dashboard is built, step by step: best model, live data, features, prediction, replay, which `st.` line makes which part | runs the same functions as the dashboard |
| [glossary.md](glossary.md) | all technical terms as Markdown, same content as the glossary on `info.html` | add new terms in both |
| [make_visuals.py](make_visuals.py) | builds every generated image: sketch, animation + keyframes, replay chart | `uv run python _visuals/make_visuals.py [sketch\|animation\|replay]` |
| [deck_style.py](deck_style.py) | dark slide style for matplotlib (deck colours, colormaps); `deck_style.use()` and `deck_style.save(fig, name)` write to `presentation/dark/` | import it in a notebook, see the file header |
| [presentation/dark/](presentation/dark/) | dark versions of Nooshin's EDA figures and the May 2024 storm chart, for the slide deck | `Karl/nooshin_dark/` (copies of Nooshin's notebooks, only the plotting changed) and `uv run python _visuals/make_storm_may2024.py` |
| [dashboard.py](dashboard.py) | the Streamlit dashboard: only the page layout | `uv run streamlit run _visuals/dashboard.py` |
| [dashboard_logic.py](dashboard_logic.py) | everything the dashboard computes (no Streamlit). Used by `dashboard.py` and the notebook | change the logic here, never twice |

**Dashboard:** `uv run streamlit run _visuals/dashboard.py` (from the repo root). It shows the GIF, the live forecast with the best model from `_models/results.csv`, a replay of past storms and the model comparison.

**Also worth adding here (on GitHub, not copied yet):** `Alex/SolarSentinel_restyled.pdf` (week 1 presentation), `Nooshin/Solar Sentinel_forcasting_plan.pdf`, `Solar Sentinel Live Geomagnetic Storm Forecasting.pdf`.

The originals stay where they are; the files here are copies. If you change the GIF, re-run the script and copy it again.
