# Features – SolarSentinel

All columns in `omni_all.csv` / `_data/<year>/omni_<year>.parquet`, plus the derived ones from `SolarSentinel.ipynb`.
Column numbers and fill values checked against the NASA docs ([HROdocum](https://omniweb.gsfc.nasa.gov/html/HROdocum.html), [omni2.text](https://spdf.gsfc.nasa.gov/pub/data/omni/low_res_omni/omni2.text)).
**Trap** = known and explained, but easy to get wrong. ⚠ = still not fully explained.

**Renamed in the cleaning pipeline** (`tools/clean_omni.py`): `temp` → `proton_temp`, `sunspot` → `sunspot_number`. All other names stay, so team code keeps working.

## 1. OMNI high-res (1 minute)

Source: NASA OMNI HRO, `omni_min<year>.asc`. "Word" = column in the NASA format file (1-based).

**Trap: all timestamps are arrival times at Earth's bow shock nose, not observation times at the spacecraft.** NASA: "Time tags … are target-arrival times and not observation times." The 30–90 min warning time is *not* in the data. A forecast must shift its target into the future itself.

| Column | Clear name | Unit | Word | Meaning | Note |
|---|---|---|---|---|---|
| `time` | Timestamp (UTC) | – | 1–4 | Start of the minute, at the bow shock nose | from year, day of year, hour, minute |
| `timeshift_s` | Time shift spacecraft → bow shock | s | 10 | How far the measurement was moved in time: Δt = n·(R_bowshock − R_spacecraft) / n·V, n = phase front normal | Negative is real, see [section 5](#5-explained-findings) |
| `b_mag` | IMF magnitude | nT | 14 | Strength of the solar wind magnetic field (mean of \|B\|) | |
| `bx_gsm` | IMF Bx | nT | 15 | Field component pointing to the Sun | GSE = GSM for Bx |
| `by_gsm` | IMF By (GSM) | nT | 18 | East–west component | |
| `bz_gsm` | IMF Bz (GSM) | nT | 19 | North–south component. **Negative (south) drives storms** | |
| `speed` | Solar wind speed | km/s | 22 | How fast the plasma flows | 2024: 31 % missing |
| `density` | Proton density | 1/cm³ | 26 | Particles per cm³ | |
| `proton_temp` (was `temp`) | Proton temperature | K | 27 | Temperature of the plasma | |
| `pressure` | Flow (ram) pressure | nPa | 28 | Push of the solar wind, ≈ 2·10⁻⁶·n·V² | |
| `e_field` | Electric field Ey | mV/m | 29 | −V·Bz: energy coupling into the magnetosphere, positive when Bz < 0 | |
| `ae` | AE index | nT | 38 | Strength of the auroral electrojets (AU − AL). Kyoto WDC | Quality differs by year, see below. 1989: **only March** |
| `al` | AL index | nT | 39 | Westward electrojet (negative = active). Kyoto WDC | same as AE |
| `au` | AU index | nT | 40 | Eastward electrojet (positive = active). Kyoto WDC | Negative is real, see section 5 |
| `sym_h` | SYM-H index | nT | 42 | Ring current, 1-minute version of Dst. Very negative = storm. Kyoto WDC, provisional | |
| `asy_h` | ASY-H index | nT | 44 | Asymmetry of the ring current. Kyoto WDC, provisional | |
| `pc_n` | Polar cap index North | mV/m | 45 | Activity over the north polar cap, station Thule. DTU Denmark, definitive 1981–2024 | ⚠ 2003: down to −64, see section 5 |

**AE / AL / AU quality by year** (NASA availability table):

| Years | Status |
|---|---|
| 1988-07 to 1989-12 | none, except March 1989 |
| 1990–2020 | provisional |
| 2021 onwards | quick look (preliminary, can still change) |

So in our test years 2022 and 2024, AE is quick-look data. Training on 1995–2020 provisional AE and testing on 2021+ quick-look AE mixes two data qualities.

## 2. OMNI2 (hourly)

Source: NASA OMNI2, `omni2_<year>.dat` / `omni2_all_years.dat`. Merged onto every minute of the same hour (`merge_asof`, backward, tolerance 1 h).

| Column | Clear name | Unit | Word | Native resolution | Meaning | Note |
|---|---|---|---|---|---|---|
| `kp` | Kp index | – (0–9) | 39 (Kp·10) | 3 h | Global geomagnetic disturbance. From 5 = storm (G1). From GFZ Potsdam | Stored as Kp·10 with x− = 10x−3 and x+ = 10x+3 (2+ = 23, 3− = 27). So `kp10/10` gives 2.3 for 2+ (true 2.33): error ≤ 0.04, fine |
| `sunspot_number` (was `sunspot`) | Sunspot number R | – | 40 | 1 day | Solar activity, 11-year cycle | SILSO **version 2** (the 2015 recalibration), for all years 1963–today |
| `dst` | Dst index | nT | 41 | 1 h | Ring current, storm strength. Kyoto | Final until 2020, provisional 2021 to ~Sep 2026, then quick look |
| `ap` | ap index | nT | 50 | 3 h | Linear version of Kp, can be averaged. GFZ Potsdam | |
| `f107` | F10.7 radio flux | sfu (10⁻²² W/m²/Hz) | 51 | 1 day | Solar UV proxy. Canadian Solar Radio Monitoring Program | **Adjusted to 1 AU**, the 20:00 UT value |

## 3. Derived in `SolarSentinel.ipynb`

These are not unclear, but they are traps in the code:

| Column | Clear name | Unit | Formula | Trap |
|---|---|---|---|---|
| `b_sum` | IMF magnitude from vector | nT | √(bx² + by² + bz²) | Not the same as `b_mag`: magnitude of the mean vector ≤ mean of magnitudes |
| `pressure_slope` | Pressure change | nPa/h | diff / Δt | `diff()` jumps across NaN gaps |
| `density_slope` | Density change | 1/cm³/h | diff / Δt | same |
| `speed_slope` | Speed change | km/s/h | diff / Δt | same |
| `temp_slope` | Temperature change | K/h | diff / Δt | same |
| `ae_future_mean` | AE mean over next 30 min | nT | mean of AE in (t, t+30] | Future: target only, never a feature |
| `logae_target` | log target | – | log1p(ae_future_mean) | Cell 8 applies `log1p` a second time |

## 4. Not loaded yet, but in the raw files

HRO words 5–9 (spacecraft IDs, number of points, % interpolated), 11–13 (RMS of time shift), 16–17 (By/Bz GSE), 20–21 (RMS of B), 23–25 (Vx/Vy/Vz), 30–31 (plasma beta, Alfvén Mach), 32–37 (spacecraft and bow shock position), 41 and 43 (SYM-D, ASY-D), 46 (magnetosonic Mach).

Spacecraft ID (word 5 = IMF, word 6 = plasma): 50 = IMP 8, 51/52 = Wind, 60 = Geotail, 71 = ACE, 99 = none.

## 5. Explained findings

Checked in our raw files (`_data/<year>/omni_min<year>.asc`), with spacecraft ID (word 5) and spacecraft X position (word 32).

| Finding | What the data show | Explanation |
|---|---|---|
| **Negative `timeshift_s`** | 1989: all IMF data from IMP 8, negative in 36 % of minutes, spacecraft median X = 9 Re. 2003: mostly Geotail (X ≈ 16 Re) and Wind when it was near Earth. 2022/2024: only Wind at L1 (X ≈ 213 Re), negative in only 0.4–0.5 %. | Near-Earth spacecraft (IMP 8, Geotail) are often **behind** the bow shock nose (≈ 10–14 Re). Then the wind reaches the target *before* the spacecraft, so Δt < 0. That is real. At L1 it is rare. Our reading: the phase front is tilted and Wind sits far off the Sun–Earth line, so n·(R_bowshock − R_spacecraft) becomes negative. The NASA docs do not state this explicitly. |
| **Spacecraft changes** | 2022 and 2024: every IMF minute comes from **Wind**, none from ACE or DSCOVR. | Live data will come from DSCOVR, so train and live data come from different spacecraft. Keep this in mind for the live dashboard. |
| **AE 1989 only ~9 % present** | Valid AE only on day 60–90 = March 1989. | NASA: no AE/AL/AU from 1988-07 to 1989-12 except March 1989. March 1989 is the big Quebec blackout storm, so that month is useful. |
| **Negative AU** (2003 down to −975 nT) | AU < −100 nT only on 1989-03-13/14, 2003-10-29 to 31 (Halloween storm), 2003-11-20, 2024-05-10 to 12 (Gannon storm), 2024-10-10/11. | AU is the *upper envelope* of the station deviations. In very strong storms the westward electrojet pushes every station negative, so even the top value is negative. Real, keep it. |
| **PCN −64** (2003) | PCN < −15 only on 2003-10-29 (Halloween storm) and 2003-12-10. | ⚠ Halloween storm: probably real. 2003-12-10: not explained. Definitive DTU data, kept. |

## 6. Feature set v1 (shared by all models)

Decided KW 48 (Thu 26.11.): every model uses exactly the same features (ADR-008). Status: **proposal v1, not frozen yet**. Freeze after the team has read it, then write "v1, frozen KW xx".
The list lives in code once: [`tools/features_v1.py`](tools/features_v1.py). Notebooks import it, nobody copies it.

| Group | Columns | Why |
|---|---|---|
| Raw inputs (1 min) | `b_mag`, `bx_gsm`, `by_gsm`, `bz_gsm`, `speed`, `density`, `proton_temp`, `pressure`, `e_field` | Solar wind at the bow shock: the cause of the storm |
| Windows | 30 min and 3 h, both ending at the issue time | Short trigger + longer loading of the magnetosphere (ADR-006) |
| Bz | mean, min, std, minutes south (Bz < 0), longest south run | Southward Bz and how long it lasts drive storms (#16) |
| Speed, density | mean, max, std | Fast, dense wind = stronger push |
| Pressure, B | mean, max | Shock arrival, field strength |
| Newell coupling | mean, max, sum | V^(4/3)·Bt^(2/3)·sin^(8/3)(θ/2), best single predictor in #1 (r = 0.73) |
| Coverage | share of valid minutes per window | Tells the model and the gap rule how much data is behind a value (ADR-007) |
| Kp | last **completed** block before issue time | The only allowed Kp input (ADR-004 rule 3) |

**Never an input:** `ae`, `al`, `au`, `sym_h`, `asy_h`, `pc_n`, `dst`, `ap`, current `kp`. They describe the storm itself (ADR-004 rule 2). The GFZ forecast is never an input either (rule 8).

**Open:** how gaps inside a window are filled (decision Mon 30.11., missing issue S). Building the window features in code is missing issue F.
