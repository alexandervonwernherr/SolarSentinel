"""Cleaning pipeline: raw OMNI files of one year -> clean Parquet + report.

Steps: load raw -> fill values to NaN -> rename (see _data/features.md) -> duplicates
-> 1-minute time grid -> impossible values to NaN -> report suspicious values -> write.
Nothing is imputed: missing stays NaN, extreme but possible values (storms!) are kept.

Run from the repo root:  uv run python _data/clean_omni.py 1989 2003 2022 2024
Reads:                   _data/<year>/omni2_<year>.dat, _data/<year>/omni_min<year>.asc
Writes:                  _data/<year>/omni_<year>_clean.parquet, _data/cleaning_report.md
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from omni_year_to_parquet import HCOLS, HFILLS, MCOLS, MFILLS, clean, make_time

DATA = OUT = Path("_data")     # clean file goes next to the raw files of its year

RENAME = {"temp": "proton_temp", "sunspot": "sunspot_number"}

# Physically impossible outside these bounds -> NaN. Deliberately wide: storms must survive.
LIMITS = {"b_mag": (0, 200), "bx_gsm": (-200, 200), "by_gsm": (-200, 200), "bz_gsm": (-200, 200),
          "speed": (100, 3000), "density": (0, 200), "proton_temp": (100, 1e8),
          "pressure": (0, 200), "e_field": (-100, 100), "ae": (0, 6000), "al": (-6000, 500),
          "au": (-1000, 3000), "sym_h": (-1500, 300), "asy_h": (0, 1500), "pc_n": (-100, 100),
          "kp": (0, 9), "sunspot_number": (0, 500), "dst": (-1500, 300), "ap": (0, 400),
          "f107": (0, 500)}
SUSPICIOUS_Z = 10  # robust z-score (median/MAD) above this is reported, not removed


def load_raw(path, cols, fills):
    df = pd.read_csv(path, sep=r"\s+", header=None, usecols=list(cols)).rename(columns=cols)
    df = clean(df, fills)
    df["time"] = make_time(df)
    return df


def clean_year(year):
    folder = DATA / str(year)
    rep = [f"## {year}", ""]

    h = load_raw(folder / f"omni2_{year}.dat", HCOLS, HFILLS)
    h["kp"] = h["kp10"] / 10.0  # stored as Kp*10: 23 = 2+, 27 = 3-, so /10 is within 0.04 of the true third
    h = h[["time", "kp", "sunspot", "dst", "ap", "f107"]].drop_duplicates("time").sort_values("time")
    m = load_raw(folder / f"omni_min{year}.asc", MCOLS, MFILLS).drop(columns=["year", "doy", "hour", "minute"])
    n_raw = len(m)

    dups = m["time"].duplicated(keep="first")
    m = m[~dups].sort_values("time")

    df = pd.merge_asof(m, h, on="time", direction="backward", tolerance=pd.Timedelta("1h"))
    df = df.rename(columns=RENAME).set_index("time")

    # empty future rows of the running year (like Alex / omni_year_to_parquet.py)
    last = df["bz_gsm"].last_valid_index()
    n_future = int((df.index > last).sum())
    df = df.loc[:last]

    grid = pd.date_range(f"{year}-01-01", last, freq="min")
    n_gap = len(grid.difference(df.index))
    off_grid = int((~df.index.isin(grid)).sum())
    df = df.reindex(grid).rename_axis("time")

    rep += [f"| Step | Rows |", "|---|---|",
            f"| raw minute rows | {n_raw:,} |",
            f"| duplicate timestamps removed | {int(dups.sum()):,} |",
            f"| empty future rows cut (after {last}) | {n_future:,} |",
            f"| timestamps off the minute grid removed | {off_grid:,} |",
            f"| missing minutes added as NaN rows | {n_gap:,} |",
            f"| **clean rows** | **{len(df):,}** |", ""]

    rep += ["| Column | missing % | impossible -> NaN | suspicious (kept) | min | max |",
            "|---|---|---|---|---|---|"]
    for col in df.columns:
        x = df[col]
        lo, hi = LIMITS.get(col, (-np.inf, np.inf))
        bad = x.notna() & ((x < lo) | (x > hi))
        df.loc[bad, col] = np.nan
        x = df[col]
        mad = (x - x.median()).abs().median()
        sus = int(((x - x.median()).abs() / (1.4826 * mad) > SUSPICIOUS_Z).sum()) if mad > 0 else 0
        rep.append(f"| `{col}` | {x.isna().mean():.1%} | {int(bad.sum()):,} | {sus:,} | {x.min():.4g} | {x.max():.4g} |")

    # physics check: mean of |B| >= |mean B| (small tolerance for rounding)
    b_vec = np.sqrt(df["bx_gsm"] ** 2 + df["by_gsm"] ** 2 + df["bz_gsm"] ** 2)
    rep += ["", f"- b_mag < vector magnitude (physically odd, kept): {int((df['b_mag'] < b_vec - 0.1).sum()):,}",
            f"- negative timeshift_s (kept, unexplained): {int((df['timeshift_s'] < 0).sum()):,}", ""]

    df = df.astype("float32")
    assert df.index.is_unique and df.index.is_monotonic_increasing
    assert len(df) == len(grid) and (df.index.year == year).all()

    (OUT / str(year)).mkdir(parents=True, exist_ok=True)
    df.to_parquet(OUT / str(year) / f"omni_{year}_clean.parquet", compression="zstd")
    return "\n".join(rep)


if __name__ == "__main__":
    report = "# Cleaning report\n\nMade by `_data/clean_omni.py`. Column meaning: `_data/features.md`.\n\n"
    report += "\n".join(clean_year(int(y)) for y in sys.argv[1:])
    (OUT / "cleaning_report.md").write_text(report, encoding="utf-8")
    print(report)
