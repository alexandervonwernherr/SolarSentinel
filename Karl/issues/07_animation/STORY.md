# Issue #7 – Animation: what a solar storm does to Earth

![storm impact](storm_impact.gif)

| | |
|---|---|
| **In one sentence** | One eruption on the Sun sends three things to Earth at different speeds. Only the slowest one, the CME, can be seen coming. |
| **Why it matters for SolarSentinel** | SolarSentinel works in the last hour before the storm hits. This animation shows why that window is short. |
| **What Karl must decide / do** | Watch the GIF and mark what is unclear. Agree the warning-time wording with the team (30–90 min or 15–60 min). |

- Animation: `storm_impact.gif` (1280×720, ~29 s, ~3 MB)
- Key frames: `keyframes/scene_1.png` … `scene_6.png`
- Re-make it: `uv run python Karl/issues/07_animation/tools/make_storm_animation.py`

## The short story

One eruption on the Sun sends **three things** to Earth.
They travel at different speeds, and each one hits a different system.
Only the slowest one (the CME) can be seen coming.
SolarSentinel works in the last hour before it hits.

**Extra terms in this story** (other terms: [glossary](../../glossary.md)):

| Term | Simply explained |
|---|---|
| **Proton** | A fast, charged particle (a hydrogen nucleus). |
| **Ionosphere** | Charged layer of air, 60–1000 km up. Radio signals bounce off it. |
| **SEU** (single event upset) | One bit in a memory chip flips from 0 to 1 or back. |
| **Faraday's law** | A changing magnetic field makes an electric field in the ground. |

## Scene by scene

| # | What you see | What happens physically | Why it matters |
|---|---|---|---|
| 1 | The Sun flashes (flare) and throws out a pink cloud (CME). | Twisted magnetic fields on the Sun snap and reconnect. The energy comes out as light (flare) and as a cloud of plasma with its own magnetic field (CME). | One eruption = three messengers: light, fast particles, CME cloud. |
| 2 | Three lanes race to Earth. Light arrives first, then the particles, the cloud last. | Light: 8 min. Fast protons: ~10 min to hours. CME: 15 h to 3 days (mostly 1–3 days), speed 250–3000 km/s. | Light and particles give no warning. Only the CME can be measured on its way. |
| 3 | The cloud passes the satellite at L1. A Bz line drops from blue (north) to red (south). A red box marks the warning window. | DSCOVR and ACE sit 1.5 million km before Earth. They measure Bz, speed and density every minute. | **Bz south** = Earth's shield can open. Warning time = 1.5 million km ÷ speed ≈ 30–90 min. NOAA says 15–60 min. Very fast storms only ~15 min. SolarSentinel turns this into a Kp forecast ~1 h ahead. |
| 4 | Earth with three shells. X-rays stop at the ionosphere (✕). Protons go to the poles. The magnetosphere opens at the front and the CME arrow goes in. | Magnetosphere = magnetic bubble that deflects the solar wind. Ionosphere = charged air layer (60–1000 km). Atmosphere = air, stops most particles and all X-rays. | People on the ground are protected. Satellites, astronauts and polar flights are less protected. |
| 5 | Five cards: power grid, GPS, shortwave radio, satellites, aircraft. Each card says its NOAA scale and its cause. | See the table below. | Each messenger has its own NOAA scale: R, S, G. Kp drives the G-scale. |
| 6 | Left: a chain from storm to "your PC is off". Right: a proton flips one bit in a satellite memory chip. A myth/fact box. | On the ground the storm hurts the PC only indirectly. Bit flips come from fast particles, not from the magnetic field. | Protect the grid and satellites, and the end device stays safe. |

## Phenomenon → speed → what it hits → effect → scale

| Phenomenon | Arrives after | What it hits | Effect | NOAA scale |
|---|---|---|---|---|
| Flare light (X-rays, EUV) | 8 min | Ionosphere, D-layer (dayside) | Shortwave (HF) radio absorbed → radio blackout, minutes to hours | **R1–R5** (by X-ray flux, M1 … X20) |
| Fast particles (protons) | ~10 min to hours | Satellites, astronauts, polar flights | Single event upsets (bit flips) in chips, sensor noise, radiation dose, HF loss at the poles | **S1–S5** (by >10 MeV proton flux) |
| CME + Bz south → geomagnetic storm | 15 h – 3 days (seen at L1 ~30–90 min before) | Magnetosphere → ionosphere currents → ground magnetic field | Changing field → electric field in the ground (Faraday) → GIC in long lines → transformer heating, blackouts (Québec 1989). GPS errors. Satellite drag (Starlink 2022). Pipeline corrosion. Telegraph sparks (Carrington 1859). | **G1–G5** = Kp 5 … 9 |

## Myth vs fact: do magnetic waves flip bits?

> **Myth (Karl's first guess):** "The end device's bits and bytes are changed by magnetic waves."
>
> **Fact:** Good question, and half right. Bits *can* flip, but not from the magnetic field.
>
> - The storm's magnetic field at the ground changes by only a few hundred to a few thousand nT over minutes (Earth's normal field is ~50,000 nT). That is far too slow and too weak to change a bit in a chip.
>   It only matters for **very long conductors** (power lines, pipelines, cables hundreds of km long). There the small electric field adds up to large currents (GIC).
> - **Real bit flips** (single event upsets) come from **fast particles**. A proton or neutron goes through a memory cell and leaves electric charge. A 0 becomes a 1.
>   This happens mostly in **satellites** and sometimes in **aircraft** (S-scale). On the ground it is rare. It comes mostly from **cosmic-ray neutrons**, all year long, not only during storms.
> - **Your PC at home fails indirectly:** power cut (grid), wrong time or position (GPS), no internet or radio link.

## Sources

- NOAA SWPC, Space Weather Scales (R, S, G; G1 = Kp 5 … G5 = Kp 9; SEU at S3; grid collapse at G5): https://www.swpc.noaa.gov/noaa-scales-explanation (now redirects to spaceweather.gov)
- NOAA SWPC, Coronal Mass Ejections (250 to ~3000 km/s, fastest reach Earth in 15–18 h): https://www.swpc.noaa.gov/phenomena/coronal-mass-ejections
- NOAA SWPC, Solar Radiation Storm (particles arrive 20 min to many hours after the event): https://www.swpc.noaa.gov/phenomena/solar-radiation-storm
- NASA SDO, Space weather – radiation (most energetic particles in 15–30 min): https://sdo.gsfc.nasa.gov/mission/spaceweather/radiation.php
- NOAA NESDIS, DSCOVR (15–60 min warning from L1): https://www.nesdis.noaa.gov/our-satellites/currently-flying/dscovr-deep-space-climate-observatory
- Québec blackout 1989 (6 million people, 9 h): https://www.space.com/12584-worst-solar-storms-sun-flares-history.html
- Starlink loss Feb 2022 (38 of 49 satellites, atmospheric drag): https://www.arrl.org/news/geomagnetic-storm-leads-to-loss-of-up-to-40-starlink-satellites
- Project sketch for colors and the 30–90 min window: `Karl/project_sketch.png`

---

## Next steps

| Step | Who | Done when |
|---|---|---|
| Watch the GIF. Mark what is still unclear. Each scene is ~5 s, maybe too fast to read. | Karl | list of unclear points written down |
| Scene 3: the label "L1: DSCOVR / ACE" slightly overlaps the CME ellipse. Note it. Do **not** change the script now. | Karl | overlap noted; fixed only in a later script change |
| Agree the warning-time wording. Project says 30–90 min. NOAA NESDIS says 15–60 min for DSCOVR. | Team | one wording used in all files |
| Optional: slow version (more seconds per scene) for the presentation, or an MP4 (needs ffmpeg). | Karl | decision made |
| Optional: link the GIF in `Karl/00_project_explained.ipynb` and the glossary (CME, Bz, GIC, SEU). | Karl | links added |
| Optional: add a real Bz/Kp example (May 2024 storm) instead of the drawn Bz line in scene 3. | Karl | example in place |
