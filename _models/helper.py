"""Shared code for all model notebooks in _models/ (ADR-008, ADR-010).

Every notebook does the same five things with it:

    from helper import TARGET, load_clean, make_dataset, split, save_result
    df = load_clean()                       # cleaned 1-minute OMNI data from _data/<year>/
    data = make_dataset(df)                 # one row per 3-hour Kp block, features + target
    train, test = split(data)               # draft split by year (ADR-002)
    ...train your model...
    save_result("LightGBM", "Alex", test["target"], y_pred, notebook="01_lightgbm_model.ipynb")

Results land in _models/results.csv (one row per model + target, a re-run replaces the row).
The feature list comes from _models/features_v1.py (feature set v1, not frozen yet).
"""
import sys
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import fbeta_score, mean_absolute_error, mean_squared_error, precision_score, r2_score, recall_score

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "_data"
RESULTS = Path(__file__).resolve().parent / "results.csv"
sys.path.insert(0, str(Path(__file__).resolve().parent))   # features_v1.py sits next to this file
from features_v1 import KP_INPUT, NEVER_INPUT, RAW_INPUTS, WINDOW_STATS, WINDOWS, feature_names  # noqa: E402

# ---- the switches: change here, never in a notebook ------------------------------------------
TARGET = "kp"            # "kp" = official Kp of the next 3-hour block (ADR-001) · "hp30" = GFZ Hp30 (roadmap_hp30.md)
LEAD_MIN = 60            # issue time = 60 min before the target block starts (ADR-005)
STORM = 5.0              # storm = Kp >= 5 (G1). Open decision 14: 5 or 5- (4.67)
# shortcut: draft split on the 4 cleaned years, upgrade to 1995-2015 / 2016-2020 / 2021-2025 (ADR-002)
# once the full OMNI history is cleaned (missing issue C, Monday 30.11.)
TRAIN_YEARS = [2003, 2024]
TEST_YEARS = [2022, 1989]
MIN_COVERAGE = 0.5       # skip blocks with < 50 % valid Bz minutes in the 3 h window (ADR-007, draft)


def load_clean(years: list[int] | None = None) -> pd.DataFrame:
    """Cleaned 1-minute OMNI data, index = time (UTC). Files: _data/<year>/omni_<year>_clean.parquet."""
    years = years or sorted(TRAIN_YEARS + TEST_YEARS)
    files = [DATA / str(y) / f"omni_{y}_clean.parquet" for y in years]
    missing = [str(f) for f in files if not f.exists()]
    if missing:
        raise FileNotFoundError(f"cleaned data missing (run _data/clean_omni.py): {missing}")
    df = pd.concat(pd.read_parquet(f) for f in files).sort_index()
    df.index = pd.to_datetime(df.index)
    return df


def _target(df: pd.DataFrame) -> pd.Series:
    """Target per 3-hour block start (UTC 00, 03, ... 21)."""
    if TARGET == "kp":
        return df["kp"].resample("3h").first()          # hourly OMNI2 Kp, same value for the whole block
    if TARGET == "hp30":
        raise NotImplementedError("Hp30 target: GFZ Hp30 archive is not in _data/ yet (see the Hp30 proposal in _visuals/info.html).")
    raise ValueError(f"TARGET must be 'kp' or 'hp30', not {TARGET!r}")


def _south_run(bz: pd.Series) -> pd.Series:
    """Minutes since Bz turned south (0 when north or missing)."""
    south = (bz < 0).astype(int)
    return south.groupby((south == 0).cumsum()).cumsum()


def window_features(df: pd.DataFrame, issue: pd.DatetimeIndex) -> pd.DataFrame:
    """Feature set v1 windows at the given issue times, from 1-minute data with RAW_INPUTS columns.

    Every window ends at the issue time and uses only the past (ADR-004 rule 4). Used for training and live.
    """
    m = df[RAW_INPUTS].asfreq("1min")                    # regular minute grid, gaps become NaN
    bt = np.hypot(m["by_gsm"], m["bz_gsm"])
    theta = np.arctan2(m["by_gsm"], m["bz_gsm"])
    m = m.assign(newell=m["speed"] ** (4 / 3) * bt ** (2 / 3) * np.abs(np.sin(theta / 2)) ** (8 / 3),
                 south=(m["bz_gsm"] < 0).astype(float).where(m["bz_gsm"].notna()),
                 south_run=_south_run(m["bz_gsm"]))
    out = pd.DataFrame(index=issue)
    for w in WINDOWS:
        n = int(pd.Timedelta(w).total_seconds() // 60)
        roll = lambda col: m[col].rolling(w, min_periods=1)  # noqa: E731
        for col, stats in WINDOW_STATS.items():
            for stat in stats:
                name = f"{col}_{stat}_{w}"
                if stat == "minutes_south":
                    out[name] = roll("south").sum().reindex(issue)
                elif stat == "longest_south_run":
                    # shortcut: a run that started before the window counts with its full length; fine for v1
                    out[name] = m["south_run"].rolling(w).max().clip(upper=n).reindex(issue)
                elif stat == "share":
                    out[name] = m["bz_gsm"].notna().rolling(w).sum().reindex(issue) / n
                else:
                    out[name] = getattr(roll(col), stat)().reindex(issue)
    return out


def make_dataset(df: pd.DataFrame) -> pd.DataFrame:
    """One row per target block: window features at issue time, last completed Kp, target."""
    target = _target(df)
    issue = target.index - pd.Timedelta(minutes=LEAD_MIN)
    issue = issue[(issue >= df.index[0]) & (issue <= df.index[-1])]
    out = window_features(df, issue)
    # last completed block before issue time (ADR-004 rule 3): the block that ended <= issue time
    last_start = issue.floor("3h") - pd.Timedelta(hours=3)
    out[KP_INPUT] = target.reindex(last_start).to_numpy()
    out["target"] = target.reindex(issue + pd.Timedelta(minutes=LEAD_MIN)).to_numpy()
    out["year"] = out.index.year
    out = out[out["coverage_share_3h"] >= MIN_COVERAGE].dropna(subset=["target", KP_INPUT])
    assert not set(out.columns) & set(NEVER_INPUT), "geomagnetic index leaked into the features"
    return out


def split(data: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Draft split by year (ADR-002). Test is used once, never for tuning (ADR-004 rule 1)."""
    return data[data["year"].isin(TRAIN_YEARS)], data[data["year"].isin(TEST_YEARS)]


def features(data: pd.DataFrame) -> pd.DataFrame:
    """X with exactly feature set v1, same columns and order for every model (ADR-008)."""
    return data[feature_names()]


def metrics(y_true, y_pred) -> dict:
    """RMSE is the comparison metric (ADR-003). Storm metrics: Kp >= STORM. F2 weights recall twice."""
    y_true, y_pred = np.asarray(y_true, float), np.asarray(y_pred, float)
    s_true, s_pred = y_true >= STORM, y_pred >= STORM
    return {
        "rmse": round(float(np.sqrt(mean_squared_error(y_true, y_pred))), 4),
        "mae": round(float(mean_absolute_error(y_true, y_pred)), 4),
        "r2": round(float(r2_score(y_true, y_pred)), 4),
        "bias": round(float(np.mean(y_pred - y_true)), 4),
        "storm_blocks": int(s_true.sum()),
        "storm_accuracy": round(float((s_true == s_pred).mean()), 4),
        "storm_recall": round(float(recall_score(s_true, s_pred, zero_division=0)), 4),
        "storm_precision": round(float(precision_score(s_true, s_pred, zero_division=0)), 4),
        "storm_f2": round(float(fbeta_score(s_true, s_pred, beta=2, zero_division=0)), 4),
    }


def save_result(model: str, owner: str, y_true, y_pred, notebook: str, notes: str = "") -> pd.DataFrame:
    """Compute the metrics and write one row to results.csv. Same model + target again = row replaced."""
    row = {"model": model, "owner": owner, "notebook": notebook, "target": TARGET,
           "test_years": " ".join(map(str, TEST_YEARS)), "n_test": len(y_true),
           **metrics(y_true, y_pred), "notes": notes, "updated": str(date.today())}
    old = pd.read_csv(RESULTS) if RESULTS.exists() else pd.DataFrame()
    if len(old):
        old = old[~((old["model"] == model) & (old["target"] == TARGET))]
    res = pd.concat([old, pd.DataFrame([row])], ignore_index=True).sort_values("rmse")
    res.to_csv(RESULTS, index=False)
    return res


if __name__ == "__main__":       # self-check: python _models/helper.py
    m = metrics([1, 2, 6, 7], [1, 2, 6, 3])
    assert m["storm_blocks"] == 2 and m["storm_recall"] == 0.5 and m["storm_precision"] == 1.0
    assert _south_run(pd.Series([-1, -2, 3, -1, np.nan, -4])).tolist() == [1, 2, 0, 1, 0, 1]
    df = load_clean()
    data = make_dataset(df)
    train, test = split(data)
    X = features(train)
    assert list(X.columns) == feature_names() and X.index.max() >= X.index.min()
    assert (data.index + pd.Timedelta(minutes=LEAD_MIN)).minute.isin([0]).all()   # issue time = block start - 60 min
    print(f"OK: {len(data)} blocks ({len(train)} train, {len(test)} test), {X.shape[1]} features, "
          f"storms train {int((train['target'] >= STORM).sum())} / test {int((test['target'] >= STORM).sum())}")
