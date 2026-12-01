"""Dark slide chart of the May 2024 storm: Bz (nT) and Kp, 7-13 May 2024.

Run from the repo root: uv run python _visuals/make_storm_may2024.py
Reads _data/2024/omni_2024_clean.parquet, writes _visuals/presentation/dark/storm_may2024.png.
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import deck_style as ds

ds.use()
d = pd.read_parquet("_data/2024/omni_2024_clean.parquet", columns=["bz_gsm", "kp"]).loc["2024-05-07":"2024-05-13"]
kp = d["kp"] / 10 if d["kp"].max() > 9 else d["kp"]  # OMNI stores Kp × 10
bz = d["bz_gsm"].rolling("10min").mean()  # 10-min mean: readable on a slide, keeps the minimum

fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(13, 6.2), sharex=True, gridspec_kw={"height_ratios": [1.3, 1]})
ax1.axhline(0, color=ds.MUTED, lw=0.8, ls=":")
ax1.plot(bz.index, bz, color=ds.BLUE, lw=1.2, label="Bz (GSM), 10-min mean")
ax1.fill_between(bz.index, bz, 0, where=bz < 0, color=ds.RED, alpha=0.35, lw=0, label="Bz south (< 0)")
ax1.set_ylabel("Bz (nT)")
ax1.legend(loc="lower left", ncol=2)
ax1.set_title("Storm of 10-11 May 2024: Bz turns south, Kp jumps to 9", loc="left")

ax2.axhspan(5, 9.5, color=ds.RED, alpha=0.12, lw=0)
ax2.step(kp.index, kp, where="post", color=ds.BEIGE, lw=2, label="Kp (3-hour blocks)")
ax2.axhline(5, color=ds.RED, lw=1, ls="--", label="Storm threshold Kp = 5")
ax2.set_ylim(0, 9.5)
ax2.set_ylabel("Kp")
ax2.legend(loc="upper left", ncol=2)
ax2.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))

print(f"min Bz (1-min) {d['bz_gsm'].min():.1f} nT, min Bz (10-min) {bz.min():.1f} nT, max Kp {kp.max():.2f}")
print(ds.save(fig, "storm_may2024"))
