"""Feature set v1: the one list every model imports (ADR-008, decided KW 48, Thu 26.11.).

    from features_v1 import RAW_INPUTS, NEVER_INPUT, WINDOWS, WINDOW_STATS, KP_INPUT

Only the lists live here. Building the window features is missing issue F (shared feature module).
Details and reasons: _data/features.md, section 6.

    python _models/features_v1.py     self-check against _data/<year>/omni_<year>_clean.parquet
"""

# solar wind at the bow shock, 1 minute, allowed as model input
RAW_INPUTS = ["b_mag", "bx_gsm", "by_gsm", "bz_gsm", "speed", "density", "proton_temp", "pressure", "e_field"]

# geomagnetic indices: the result of the storm, not its cause -> never in X (ADR-004 rule 2)
NEVER_INPUT = ["ae", "al", "au", "sym_h", "asy_h", "pc_n", "dst", "ap", "kp"]

# windows that end at the issue time (ADR-006)
WINDOWS = ["30min", "3h"]
WINDOW_STATS = {
    "bz_gsm": ["mean", "min", "std", "minutes_south", "longest_south_run"],
    "speed": ["mean", "max", "std"],
    "density": ["mean", "max", "std"],
    "pressure": ["mean", "max"],
    "b_mag": ["mean", "max"],
    "newell": ["mean", "max", "sum"],   # V^(4/3) * Bt^(2/3) * sin^(8/3)(theta/2), Newell 2008, see #16
    "coverage": ["share"],              # share of valid minutes, ADR-007
}

# the only Kp input: last completed block before issue time (ADR-004 rule 3)
KP_INPUT = "kp_last_completed_block"


def feature_names() -> list[str]:
    """Flat column names, e.g. 'bz_gsm_min_30min'. Same order for every model."""
    return [f"{col}_{stat}_{w}" for w in WINDOWS for col, stats in WINDOW_STATS.items() for stat in stats] + [KP_INPUT]


if __name__ == "__main__":
    from pathlib import Path

    import pandas as pd

    assert not set(RAW_INPUTS) & set(NEVER_INPUT), "a column is input and forbidden at the same time"
    names = feature_names()
    assert len(names) == len(set(names)) and not any(n in NEVER_INPUT for n in names)
    for f in sorted((Path(__file__).resolve().parent.parent / "_data").glob("*/omni_*_clean.parquet")):
        cols = set(pd.read_parquet(f).columns)
        missing = (set(RAW_INPUTS) | set(NEVER_INPUT)) - cols
        assert not missing, f"{f.name}: missing {missing}"
        print(f"ok {f.name}")
    print(f"OK: {len(RAW_INPUTS)} raw inputs, {len(names)} window features, {len(NEVER_INPUT)} forbidden")
