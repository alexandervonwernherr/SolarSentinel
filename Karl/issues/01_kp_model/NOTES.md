# Issue #1 – Physics-based Kp from solar wind (notes, DRAFT)

| | |
|---|---|
| **In one sentence** | A published formula (Newell 2008) turns solar wind into a Kp estimate. It beats "carry forward" (persistence) on error, but this is only a first look. |
| **Why it matters for SolarSentinel** | It is an easy-to-explain baseline. The ML models must beat it. It also shows that the live NOAA data can be used. |
| **What Karl must decide / do** | Check the open questions with Nooshin. Review the Alex comment, then post it. |

Notebook: `01_kp_physics_baseline.ipynb` (same folder). State: 2026-11-25, first look only.
Terms: [glossary](../../glossary.md).

## Formulas

**Coupling function** = a number that says how much solar wind energy gets into Earth's magnetic shield.

| name | formula | source |
|---|---|---|
| clock angle θ | θ = atan2(By, Bz), GSM. 0 = north, 180° = south | standard |
| transverse field | Bt = √(By² + Bz²) [nT] | standard |
| Newell coupling dΦ/dt | v^(4/3) · Bt^(2/3) · sin^(8/3)(θ/2), v in km/s, B in nT | Newell, Sotirelis, Liou, Meng, Rich 2007, JGR 112, doi:10.1029/2006JA012015 |
| viscous term | n^(1/2) · v², n in cm⁻³ | Newell, Sotirelis, Liou, Rich 2008, JGR 113, doi:10.1029/2007JA012825 |
| **Newell 2008 Kp** | Kp = 0.05 + 2.224·10⁻⁴ · dΦ/dt + 2.844·10⁻⁶ · n^(1/2) v² (r = 0.866) | Newell et al. 2008, as quoted in Scolini et al. 2018, arXiv:1712.05847, eq. 4 |
| rectified E-field VBs | v · max(−Bz, 0) / 1000 [mV/m] | Burton, McPherron, Russell 1975 (Dst model) idea |
| Wing Kp (not used) | neural network, inputs: solar wind (v, n, IMF Bz, Bt …) + nowcast Kp; 1 h and 4 h ahead | Wing et al. 2005, "Kp forecast models", JGR 110. SWPC stopped it in June 2018 and uses the Geospace model now (swpc.noaa.gov/products/wing-kp, web archive) |

- Not verified: the original Newell 2008 PDF (paywalled). One other secondary source writes 2.244·10⁻⁴ instead of 2.224·10⁻⁴.
- Boberg et al. 2000 (neural-net Kp) was not checked, so no formula from it.

## Results (3-hour blocks, block kept if ≥ 50 % of minutes have solar wind)

Storm = Kp ≥ 5- (4.67). Estimates clipped to 0–9. Fits trained on 2003 + 2024.

| year | estimate | MAE | RMSE | storm blocks | recall | precision |
|---|---|---|---|---|---|---|
| 2003 (train) | Newell 2008 published | 0.58 | 0.74 | 428 | 0.52 | 0.73 |
| 2003 (train) | persistence | 0.71 | 0.93 | 428 | 0.58 | 0.58 |
| 2024 (train) | Newell 2008 published | 0.59 | 0.73 | 110 | 0.61 | 0.84 |
| 2024 (train) | persistence | 0.66 | 0.89 | 110 | 0.62 | 0.62 |
| 2022 (test) | Newell 2008 published | 0.59 | 0.73 | 99 | 0.32 | 0.58 |
| 2022 (test) | Newell 2008 refit | 0.64 | 0.78 | 99 | 0.19 | 0.90 |
| 2022 (test) | log Newell fit | 0.83 | 1.01 | 99 | 0.00 | – |
| 2022 (test) | VBs fit | 0.90 | 1.08 | 99 | 0.15 | 0.71 |
| 2022 (test) | persistence | 0.68 | 0.91 | 99 | 0.40 | 0.40 |
| 1989 (test) | Newell 2008 published | 0.55 | 0.71 | 74 | 0.57 | 0.88 |
| 1989 (test) | persistence | 0.70 | 0.92 | 74 | 0.59 | 0.63 |

Usable blocks: 1989 538 (18 %), 2003 2840 (97 %), 2022 2831 (97 %), 2024 2576 (88 %).
Correlation with Kp on 2003 + 2024 (linear r): Newell 0.73, viscous 0.70, VBs 0.60.

**Coverage numbers, one clarification:** the coverage in this folder is for the **whole year**. Example: 2003 speed = 88 % of minutes (notebook, section 1). `Karl/00_project_explained.ipynb` shows 53 % for 2003. That number covers only the storm window 28 Oct – 1 Nov, and only Bz. Both numbers are right.

**Short version:** the published formula beats persistence on MAE, RMSE and precision. But the peaks of the 1989 and 2003 storms fall into data gaps. Our own refits are worse (too little data).

## Open questions for Nooshin

1. Target: 3-hour Kp block (official) or hourly? Which lead time do we promise: 1 h or "next block"?
2. Storm threshold: does Kp 5- count as storm? (We did, like NOAA G1 rounding. ADR-001 uses Kp ≥ 5.)
3. Gaps: drop blocks with < 50 % data (as here), or interpolate short gaps first?
4. Should the Newell terms go into LightGBM as features (block mean, max, last hour)?
5. Training years: can we convert 1995–2025 OMNI now, so a refit has enough storms?

## Issue comment for Alex (draft, Karl posts it)

> Yes, we can use it. I checked https://www.spaceweather.gov/products/solar-wind?layout=rtsw on 2026-11-25.
> The old files `products/solar-wind/mag-1-day.json` and `plasma-1-day.json` are gone (404).
> The page now loads `https://services.swpc.noaa.gov/json/rtsw/rtsw_mag_1m.json` and `rtsw_wind_1m.json`.
>
> - 1-minute values, last ~24 h, newest row a few minutes old.
> - Rows for 3 spacecraft (SOLAR1, ACE, IMAP). `active = true` marks the one NOAA uses (SOLAR1 today).
> - Mag: `bt`, `bx/by/bz_gsm`. Wind: `proton_speed`, `proton_density`, `proton_temperature`.
> - That is all we need for the Newell coupling function and the Newell 2008 Kp formula. The notebook `Karl/issues/01_kp_model/01_kp_physics_baseline.ipynb` (section 8) computes it live.
> - Difference to our OMNI data: NOAA values are at L1 and **not time-shifted** to Earth. We add the travel time (~1.5 million km / speed, so ~30–60 min) ourselves.
> - Only 1 day of history, so for training we keep OMNI. RTSW is for the live forecast.

---

## Next steps

| Step | Who | Done when |
|---|---|---|
| Review the Alex comment, then post it on issue #1. | Karl | comment visible on GitHub |
| Check the Kp source: OMNI2 `kp` vs GFZ definitive Kp. | Nooshin | version named in ADR-001 |
| Answer open questions 1–5 above. | Karl + Nooshin | answers written in this file |
| Verify the Newell 2008 coefficient (2.224 vs 2.244) against the original paper. | Karl | paper checked, value confirmed |
| Convert full OMNI 1995–2025 and redo the fit. | Karl + Nooshin | new results table |
| Shift the target by 1 h and 3 h. Redo the metrics. | Karl + Nooshin | metrics table with shifted target |
| Give the Newell terms to LightGBM and check feature importance. | Karl + Nooshin | importance list written down |
| Add the L1 → Earth time shift for the live NOAA data. | Karl + Alex (code) | shift in the live path |
