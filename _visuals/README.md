# _visuals – presentation material for everyone

One place for everything you show: animation, images, slides, dashboard screenshots.

Open the HTML pages through a small local server so images load: `uv run python -m http.server 8503 --directory _visuals`, then http://localhost:8503/info.html
Put new material here, not in personal folders, so the team finds it.

| File | What | Source / how to rebuild |
|---|---|---|
| [animation/storm_part1.mp4](animation/storm_part1.mp4) · [part 2](animation/storm_part2.mp4) | New storm animation for the final talk: 2 × 15 s, 1920×1080, 30 fps, camera flight Sun → L1 with the real Bz of May 2024, then Earth's shields, NOAA scales and the domino chain to your PC | [animation/remotion/](animation/remotion/README.md) (#7) |
| [animation/storm_impact.gif](animation/storm_impact.gif) | What a solar storm does to Earth (Sun → L1 → Earth), dark deck style, ~29 s, 1280×720, 12 fps. Also cut for the slides: [part 1](animation/storm_part1_sun_to_earth.gif) (scenes 1–3, Sun → L1, ~13 s) and [part 2](animation/storm_part2_on_earth.gif) (scenes 4–6, on Earth, ~16 s) | `uv run python _visuals/make_visuals.py animation` (#7) |
| [animation/keyframes/](animation/keyframes/) | the 6 scenes of the GIF as PNG, for slides | same script |
| [animation/STORY.md](animation/STORY.md) | the story text that goes with the GIF | Karl, #7 |
| [project_sketch.png](project_sketch.png) | project sketch: data → model → dashboard | `uv run python _visuals/make_visuals.py sketch` |
| [SolarSentinel.jpg](SolarSentinel.jpg) | project picture | Karl |
| [info.html](info.html) | **information page**: project at a glance, where to find what, searchable glossary (82 terms). Text version: [glossary.md](glossary.md) | edit the HTML directly |
| [presentation.html](presentation.html) | **midterm presentation** (02.12.), 40 slides: 1–17 are presented (physics → use cases → project → A data → next steps, decisions, questions), then outlook B/C and backup. Arrow keys or click, `#5` jumps to slide 5, `N` shows the speaker notes, `?static` turns off motion. PowerPoint copy: `Karl/SolarSentinel_Week3_Midterm.pptx` (one picture per slide plus speaker notes) | exported from the Claude Slides deck; images in `presentation/` (cover, background, `dark/` figures, `solar_cycle_kp.png`, `solar1_vs_omni.png`) and `animation/` |
| [glossary.md](glossary.md) | all technical terms as Markdown, same content as the glossary on `info.html` | add new terms in both |
| [make_visuals.py](make_visuals.py) | builds every generated image: sketch, animation + keyframes, replay chart | `uv run python _visuals/make_visuals.py [sketch\|animation\|replay]` |
| [deck_style.py](deck_style.py) | dark slide style for matplotlib (deck colours, colormaps); `deck_style.use()` and `deck_style.save(fig, name)` write to `presentation/dark/` | import it in a notebook, see the file header |
| [presentation/dark/](presentation/dark/) | dark versions of Nooshin's EDA figures and the May 2024 storm chart, for the slide deck | `Karl/nooshin_dark/` (copies of Nooshin's notebooks, only the plotting changed) and `uv run python _visuals/make_storm_may2024.py` |
| [web-app/](web-app/) | the Solar Sentinel web app (Streamlit): live Kp forecast, aurora map, story, track record, storm replay, what-if lab, method, data, FAQ; phones get one compact page. Details: [web-app/README.md](web-app/README.md) | `cd _visuals/web-app` then `uv run --with-requirements requirements.txt streamlit run streamlit_app.py` |

**Web app:** online at [sunamp.streamlit.app](https://sunamp.streamlit.app) (`?view=mobile` shows the phone page). Built on Nooshin's app (`Nooshin/app/`).

**Also worth adding here (on GitHub, not copied yet):** `Alex/SolarSentinel_restyled.pdf` (week 1 presentation), `Nooshin/Solar Sentinel_forcasting_plan.pdf`, `Solar Sentinel Live Geomagnetic Storm Forecasting.pdf`.

The originals stay where they are; the files here are copies. If you change the GIF, re-run the script and copy it again.
