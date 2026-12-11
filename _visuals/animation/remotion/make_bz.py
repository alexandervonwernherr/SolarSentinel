"""Writes src/bz_may2024.json: OMNI Bz (GSM, nT), 10-min means, 10 May 2024 15:00-22:00 UTC (storm onset ~17:05)."""
import json
from pathlib import Path

import pandas as pd

HERE = Path(__file__).parent
d = pd.read_parquet(HERE.parents[2] / "_data/2024/omni_2024_clean.parquet", columns=["bz_gsm"])
bz = d.loc["2024-05-10 15:00":"2024-05-10 21:59", "bz_gsm"].resample("10min").mean().interpolate()
assert len(bz) == 42 and bz.min() < -30, (len(bz), bz.min())
(HERE / "src/bz_may2024.json").write_text(json.dumps([round(v, 1) for v in bz]))
print(len(bz), bz.min(), bz.idxmin())
