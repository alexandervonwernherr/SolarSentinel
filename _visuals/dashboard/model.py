"""Everything the dashboard computes, without Streamlit. app.py only draws the page.

Three parts, top to bottom:
1. GRU seed ensemble (Nooshin, notebooks 05b and 07): the forecast.
2. LightGBM (Nooshin, notebook 04): second opinion, from 68 window features.
3. Live data: NOAA solar wind at L1 (fetch from Alex's fetch_dscovr.ipynb), stored in a ring buffer
   on disk, shifted to Earth by distance / speed.

Gaps in live data are filled with carry-forward, not SAITS: the GRUs give the same test score
(RMSE 0.7704 with carry-forward, 0.7707 with SAITS in notebook 07), so no extra model is needed live.

    uv run python _visuals/dashboard/model.py            # self-checks (about 1 minute)
    uv run python _visuals/dashboard/model.py --record   # record live data every minute, no browser needed
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import torch.nn.functional as F

ROOT = Path(__file__).resolve().parents[2]
MODELS = ROOT / "Nooshin/results/notebook_05b/models"
PROTOCOL = ROOT / "Nooshin/results/notebook_07/evaluation_protocol.json"
DATA = ROOT / "Nooshin/results/notebook_03"
SEEDS = (43, 143, 243)

WINDOW = 180
RAW_CHANNELS = ["bz_gsm", "speed", "density", "by_gsm", "b_mag"]   # order of the notebook 03 windows
N_VALUES, N_STATIC = 6, 5                                           # bz, speed, ln n, by, ln|B|, ln Newell
MAX_TERMINAL_FILL, MAX_INTERNAL_FILL = 4, 20                        # minutes, notebook 03 gap policy
MIN_JOINT_MINUTES, FRESH_MINUTES = 144, 5                           # eligibility rule, notebook 03


class GRUModel(nn.Module):
    """Same layout as notebook 05: 2 GRU layers, last hidden state + static inputs -> 5 outputs."""

    def __init__(self, hidden=64, layers=2, dropout=0.1, n_out=5):
        super().__init__()
        self.gru = nn.GRU(N_VALUES + 9, hidden, num_layers=layers, dropout=dropout, batch_first=True)
        self.head = nn.Sequential(nn.Linear(hidden + N_STATIC, hidden), nn.ReLU(),
                                  nn.Dropout(dropout), nn.Linear(hidden, n_out))

    def forward(self, x, s):
        _, h_last = self.gru(x)
        return self.head(torch.cat([h_last[-1], s], dim=1))


def load_ensemble():
    """The three single-target GRUs (final models on all training years) and the notebook 07 rules."""
    members = []
    for seed in SEEDS:
        d = torch.load(MODELS / f"single_target_seed{seed}_final.pt", map_location="cpu", weights_only=False)
        if d["n_aux"] != 0:
            raise ValueError(f"seed {seed}: expected a single-target model.")
        model = GRUModel(**d["config"])
        model.load_state_dict(d["state"])
        members.append((model.eval(), {k: torch.as_tensor(v, dtype=torch.float32) for k, v in d["scaler"].items()}))
    rules = json.loads(PROTOCOL.read_text(encoding="utf-8"))["seed_ensemble"]
    if rules["primary"] != "Upper 90% quantile of Kp" or rules["interval_kept"] != "Conformalized 80%, global":
        raise ValueError("Notebook 07 rules changed; update predict().")
    return {"members": members, "threshold": rules["thresholds"]["Upper 90% quantile of Kp"],
            "margin": rules["cqr_global"]}


def carry_policy(raw):
    """Notebook 03 carry-forward on (n, 180, k): fill gaps <= 20 min inside, <= 4 min at the end."""
    observed = np.isfinite(raw)
    n = raw.shape[1]
    pos = np.arange(n, dtype=np.int16)[None, :, None]
    prev_obs = np.maximum.accumulate(np.where(observed, pos, -1), axis=1)
    next_obs = np.minimum.accumulate(np.where(observed, pos, n)[:, ::-1, :], axis=1)[:, ::-1, :]
    missing = ~observed
    internal = missing & (prev_obs >= 0) & (next_obs < n)
    terminal = missing & (prev_obs >= 0) & (next_obs >= n)
    fill = (internal & (next_obs - prev_obs - 1 <= MAX_INTERNAL_FILL)) | \
           (terminal & ((n - 1) - prev_obs <= MAX_TERMINAL_FILL))
    carry_value = np.take_along_axis(raw, np.maximum(prev_obs, 0), axis=1)
    return np.where(observed, raw, np.where(fill, carry_value, np.nan)).astype(np.float32)


def newell_coupling(bz, v, by):
    half_sin = np.abs(np.sin(np.arctan2(by, bz) / 2))
    return v ** (4 / 3) * np.hypot(by, bz) ** (2 / 3) * half_sin ** (8 / 3)


def static_inputs(last_kp, target_block_utc):
    """Kp of the last completed block + season and UT of the target block midpoint (notebook 03)."""
    mid = pd.DatetimeIndex(target_block_utc) + pd.Timedelta(minutes=90)
    year = (mid.day_of_year - 1 + mid.hour / 24 + mid.minute / 1440) / np.where(mid.is_leap_year, 366.0, 365.0)
    ut = (mid.hour + mid.minute / 60) / 24
    return np.column_stack([np.asarray(last_kp, dtype=np.float64),
                            np.sin(2 * np.pi * year), np.cos(2 * np.pi * year),
                            np.sin(2 * np.pi * ut), np.cos(2 * np.pi * ut)]).astype(np.float32)


def build_inputs(raw):
    """(n, 180, 5) raw minutes (NaN = missing) -> (n, 180, 15) unscaled values + masks, as in notebook 05."""
    raw = np.asarray(raw, dtype=np.float32)
    observed = np.isfinite(raw)
    policy = carry_policy(raw[:, :, :3])
    filled_mask = ~observed[:, :, :3] & np.isfinite(policy)
    policy[:, :, 2] = np.log1p(policy[:, :, 2])
    with np.errstate(invalid="ignore"):
        newell = newell_coupling(raw[:, :, 0].astype(np.float64), raw[:, :, 1].astype(np.float64),
                                 raw[:, :, 3].astype(np.float64))
    common = np.stack([raw[:, :, 3], np.log1p(raw[:, :, 4]), np.log1p(newell)], axis=2).astype(np.float32)
    masks = np.concatenate([observed, filled_mask, np.isfinite(newell)[:, :, None]], axis=2).astype(np.float32)
    return np.concatenate([policy, common], axis=2), masks


def eligible(raw):
    """Notebook 03 rule on original observations: >= 144 jointly observed minutes, one in the last 5."""
    joint = np.isfinite(np.asarray(raw)[:, :, :3]).all(axis=2)
    return (joint.sum(axis=1) >= MIN_JOINT_MINUTES) & joint[:, -FRESH_MINUTES:].any(axis=1)


@torch.no_grad()
def predict(ens, raw, last_kp, target_block_utc, batch=4096):
    """Ensemble forecast: Kp, quantiles, storm probability, warning and 80% interval per window."""
    values, masks = build_inputs(raw)
    s_raw = static_inputs(last_kp, target_block_utc)
    keys = ["kp", "q10", "q50", "q90", "p"]
    per_member = []
    for model, sc in ens["members"]:
        out = {k: [] for k in keys}
        for i in range(0, len(values), batch):
            v = (torch.from_numpy(values[i:i + batch]) - sc["value_mean"]) / sc["value_std"]
            x = torch.cat([torch.nan_to_num(v, nan=0.0), torch.from_numpy(masks[i:i + batch])], dim=2)
            s = (torch.from_numpy(s_raw[i:i + batch]) - sc["static_mean"]) / sc["static_std"]
            r = model(x, s)
            m, sd = sc["kp_mean"], sc["kp_std"]
            q50 = m + sd * r[:, 1]
            dec = {"kp": m + sd * r[:, 0], "q10": q50 - sd * F.softplus(r[:, 2]), "q50": q50,
                   "q90": q50 + sd * F.softplus(r[:, 3])}
            for k in ["kp", "q10", "q50", "q90"]:
                out[k].append(dec[k].clamp(0, 9).numpy())
            out["p"].append(torch.sigmoid(r[:, 4]).numpy())
        per_member.append({k: np.concatenate(v).astype(np.float64) for k, v in out.items()})
    f = {k: np.mean([m[k] for m in per_member], axis=0) for k in keys}
    f["warning"] = f["q90"] >= ens["threshold"]
    f["low"] = np.minimum(np.clip(f["q10"] - ens["margin"], 0, 9), f["q50"])
    f["high"] = np.maximum(np.clip(f["q90"] + ens["margin"], 0, 9), f["q50"])
    f["eligible"] = eligible(raw)
    return f


def load_split(split):
    """Stored notebook 03 windows of one split, with their forecast-table rows."""
    table = pd.read_parquet(DATA / "forecast_table.parquet")
    with np.load(DATA / f"sequence_inputs_{split}.npz", allow_pickle=False) as d:
        a = {k: d[k] for k in ["raw", "carry", "issue_utc"]}
    rows = table[table["split"].astype(str) == split].reset_index(drop=True)
    issues = pd.to_datetime(a["issue_utc"], format="%Y-%m-%dT%H:%M:%SZ", utc=True)
    if not pd.DatetimeIndex(issues).equals(pd.DatetimeIndex(rows["issue_utc"])):
        raise ValueError(f"{split}: windows and forecast table are not aligned.")
    return a, rows


# ---------------------------------------------------------------------------
# LightGBM of notebook 04 as second opinion: the 68 window features of notebook 03
# ---------------------------------------------------------------------------
LGBM = ROOT / "Nooshin/results/notebook_04"
FEATURE_WINDOWS = {"30min": 30, "3h": 180}
MIN_SUPPORT = 0.5                                   # a statistic needs at least half of its window observed
L0_M, MU0_FACTOR = 7 * 6.371e6, 1.0e7               # Akasofu scale length (m), 4*pi/mu0 (SI)


def window_features(raw):
    """Notebook 03 window features from original observations only (copied from its cell 20, same names)."""
    x = np.asarray(raw, dtype=np.float64)
    bz, v, n_p, by, b = (x[:, :, i] for i in range(5))
    bt = np.hypot(by, bz)
    half_sin = np.abs(np.sin(np.arctan2(by, bz) / 2))
    derived = {
        "bz_gsm": bz, "speed": v, "density": n_p, "b_mag": b, "by_gsm": by, "bt": bt,
        "pressure": 2e-6 * n_p * v ** 2,
        "newell": v ** (4 / 3) * bt ** (2 / 3) * half_sin ** (8 / 3),
        "kan_lee": 1e-3 * v * bt * half_sin ** 2,
        "akasofu": MU0_FACTOR * (v * 1e3) * (b * 1e-9) ** 2 * half_sin ** 4 * L0_M ** 2 / 1e9,
        "vbs": 1e-3 * v * np.maximum(-bz, 0.0),
    }
    out = {}
    for w, length in FEATURE_WINDOWS.items():
        part = slice(WINDOW - length, WINDOW)
        need = int(np.ceil(MIN_SUPPORT * length))

        def stats(values):
            values = values[:, part]
            ok = np.isfinite(values)
            count = ok.sum(axis=1)
            enough = count >= need
            mean = np.where(ok, values, 0.0).sum(axis=1) / np.maximum(count, 1)
            dev = np.where(ok, values - mean[:, None], 0.0)
            std = np.sqrt((dev ** 2).sum(axis=1) / np.maximum(count - 1, 1))
            m = lambda a: np.where(enough, a, np.nan)  # noqa: E731
            return {"mean": m(mean), "std": m(std), "min": m(np.where(ok, values, np.inf).min(axis=1)),
                    "max": m(np.where(ok, values, -np.inf).max(axis=1)), "enough": enough}

        s = {k: stats(val) for k, val in derived.items()}
        bz_ok = np.isfinite(bz[:, part])
        south = bz_ok & (bz[:, part] < 0)
        run = longest = np.zeros(len(x), dtype=np.int32)
        for k in range(length):
            run = np.where(south[:, k], run + 1, 0)
            longest = np.maximum(longest, run)
        enough_bz = s["bz_gsm"]["enough"]
        out.update({
            f"bz_gsm_mean_{w}": s["bz_gsm"]["mean"], f"bz_gsm_min_{w}": s["bz_gsm"]["min"],
            f"bz_gsm_std_{w}": s["bz_gsm"]["std"],
            f"bz_gsm_minutes_south_{w}": np.where(enough_bz, south.sum(axis=1), np.nan),
            f"bz_gsm_longest_south_run_{w}": np.where(enough_bz, longest, np.nan),
            f"speed_mean_{w}": s["speed"]["mean"], f"speed_max_{w}": s["speed"]["max"],
            f"speed_std_{w}": s["speed"]["std"],
            f"density_mean_{w}": s["density"]["mean"], f"density_max_{w}": s["density"]["max"],
            f"density_std_{w}": s["density"]["std"],
            f"pressure_mean_{w}": s["pressure"]["mean"], f"pressure_max_{w}": s["pressure"]["max"],
            f"b_mag_mean_{w}": s["b_mag"]["mean"], f"b_mag_max_{w}": s["b_mag"]["max"],
            f"newell_mean_{w}": s["newell"]["mean"], f"newell_max_{w}": s["newell"]["max"],
            f"newell_sum_{w}": s["newell"]["mean"] * length,
            f"coverage_share_{w}": bz_ok.sum(axis=1) / length,
            f"by_gsm_mean_{w}": s["by_gsm"]["mean"], f"by_gsm_std_{w}": s["by_gsm"]["std"],
            f"bt_mean_{w}": s["bt"]["mean"],
            f"kan_lee_mean_{w}": s["kan_lee"]["mean"], f"kan_lee_max_{w}": s["kan_lee"]["max"],
            f"akasofu_mean_{w}": s["akasofu"]["mean"], f"akasofu_max_{w}": s["akasofu"]["max"],
            f"vbs_mean_{w}": s["vbs"]["mean"], f"vbs_max_{w}": s["vbs"]["max"],
            f"plasma_coverage_share_{w}": np.isfinite(v[:, part]).sum(axis=1) / length,
        })
    return pd.DataFrame(out)


def lgbm_features(raw, last_kp, target_block_utc):
    """All 68 inputs of notebook 04: window features, last Kp, season/UT terms and data ages (notebook 03)."""
    f = window_features(raw)
    static = static_inputs(last_kp, target_block_utc).astype(np.float64)
    for i, name in enumerate(["kp_last_completed_block", "season_sin", "season_cos", "ut_sin", "ut_cos"]):
        f[name] = static[:, i]
    observed = np.isfinite(np.asarray(raw)[:, :, :3])
    joint = observed.all(axis=2)

    def age(obs):                                   # minutes since the last observed minute, NaN if none
        last = (WINDOW - 1) - np.argmax(obs[:, ::-1], axis=1)
        return np.where(obs.any(axis=1), (WINDOW - 1) - last, np.nan)
    f["joint_observed_minutes"] = joint.sum(axis=1)
    f["joint_age_minutes"] = age(joint)
    for c, ch in enumerate(["bz_gsm", "speed", "density"]):
        f[f"age_minutes_{ch}"] = age(observed[:, :, c])
    return f


def load_lgbm():
    """The boosters of notebook 04 and their rules (interval margin, warning threshold)."""
    import lightgbm as lgb
    h = json.loads((LGBM / "notebook_04_handoff.json").read_text(encoding="utf-8"))
    if (h["warnings"]["primary"] != "Upper 90% quantile of Kp"
            or h["intervals"]["kept_on_validation"] != "Conformalized 80%, global"
            or h["models"]["storm_classifier"]["calibration"] != "raw"):
        raise ValueError("Notebook 04 rules changed; update predict_lgbm().")
    names = ["kp_regression", "kp_quantile_10", "kp_quantile_50", "kp_quantile_90", "storm_classifier"]
    return {"boosters": {n: lgb.Booster(model_file=str(LGBM / "models" / f"{n}.txt")) for n in names},
            "features": h["features"]["all"], "margin": h["intervals"]["global_margin_kp"],
            "threshold": h["warnings"]["thresholds_training_oof_max_hss"]["Upper 90% quantile of Kp"]}


def predict_lgbm(m, raw, last_kp, target_block_utc):
    """LightGBM forecast in the same form as predict(): kp, q10/q50/q90, p, warning, low/high."""
    X = lgbm_features(raw, last_kp, target_block_utc)[m["features"]].to_numpy(dtype=np.float64)
    b = m["boosters"]
    q = np.clip(np.sort(np.column_stack([b[f"kp_quantile_{k}"].predict(X) for k in (10, 50, 90)]), axis=1), 0, 9)
    f = {"kp": np.clip(b["kp_regression"].predict(X), 0, 9), "q10": q[:, 0], "q50": q[:, 1], "q90": q[:, 2],
         "p": np.clip(b["storm_classifier"].predict(X), 0, 1)}
    f["warning"] = f["q90"] >= m["threshold"]
    f["low"] = np.minimum(np.clip(f["q10"] - m["margin"], 0, 9), f["q50"])
    f["high"] = np.maximum(np.clip(f["q90"] + m["margin"], 0, 9), f["q50"])
    return f


def selfcheck_lgbm():
    """Live features equal notebook 03's stored features; test RMSE equals notebook 07 (0.7870)."""
    a, rows = load_split("test")
    m = load_lgbm()
    stored = pd.read_parquet(DATA / "features.parquet").set_index("issue_utc")
    stored = stored.loc[pd.DatetimeIndex(rows["issue_utc"]), m["features"]].to_numpy(dtype=np.float64)
    mine = lgbm_features(a["raw"], rows["last_kp"].to_numpy(), rows["target_block_utc"])[m["features"]].to_numpy()
    same_nan = np.array_equal(np.isnan(mine), np.isnan(stored))
    diff = float(np.nanmax(np.abs(mine - stored)))
    assert same_nan and diff < 1e-6, f"features differ from notebook 03 (max diff {diff}, same NaN {same_nan})"
    sel = (rows["evaluation_period"].astype(str) == "test_2021_2025").to_numpy()
    f = predict_lgbm(m, a["raw"][sel], rows["last_kp"].to_numpy()[sel], rows["target_block_utc"][sel])
    rmse = float(np.sqrt(np.mean((f["kp"] - rows["target_kp"].to_numpy()[sel]) ** 2)))
    print(f"LightGBM: 68 features equal notebook 03 (max diff {diff:.1e}); test 2021-2025 RMSE {rmse:.4f}")
    assert abs(rmse - 0.7870) < 0.0005, "does not reproduce notebook 07 (LightGBM RMSE 0.7870)"


# ---------------------------------------------------------------------------
# Live data: NOAA real-time solar wind at L1, shifted to Earth like OMNI
# ---------------------------------------------------------------------------
NOAA = "https://services.swpc.noaa.gov"
# shortcut: fixed L1 -> bow-shock distance (1.5e6 km minus ~13 Earth radii); use the spacecraft position once needed
L1_TO_BOW_SHOCK_KM = 1.42e6


BUFFER = Path(__file__).with_name("live_buffer.parquet")   # recorded live data, not for git
# shortcut: 30 days of minutes (~45k rows, ~2 MB); move to a database if months must be kept
BUFFER_KEEP = pd.Timedelta(days=30)
LIVE_COLUMNS = {"bz_gsm": "bz_gsm", "by_gsm": "by_gsm", "bt": "b_mag", "proton_speed": "speed",
                "proton_density": "density", "proton_temperature": "proton_temp"}


def fetch(product):
    """One NOAA RTSW 1-minute product (Alex, fetch_dscovr.ipynb), plus: keep only the active spacecraft."""
    import requests
    r = requests.get(f"{NOAA}/json/rtsw/{product}", timeout=30)
    r.raise_for_status()
    rows = r.json()
    df = pd.DataFrame(rows[1:], columns=rows[0]) if isinstance(rows[0], list) else pd.DataFrame(rows)  # old layout: header row
    df = df[df["active"].astype(str).str.lower() == "true"]
    df["time_tag"] = pd.to_datetime(df["time_tag"], utc=True)
    df = df.set_index("time_tag")
    return df[~df.index.duplicated(keep="last")].sort_index()


def update_buffer(path=BUFFER, received=None):
    """Append the newest NOAA minutes to the ring buffer on disk and return it.

    Per minute: the 6 values, the spacecraft (`source`) and when we first received it (`received`),
    so a later replay knows what the dashboard could have known at each moment (issue #4)."""
    received = pd.Timestamp.now(tz="UTC").floor("s") if received is None else received
    mag, wind = fetch("rtsw_mag_1m.json"), fetch("rtsw_wind_1m.json")
    num = lambda d, cols: d[cols].apply(pd.to_numeric, errors="coerce")
    new = num(mag, ["bz_gsm", "by_gsm", "bt"]).join(
        num(wind, ["proton_speed", "proton_density", "proton_temperature"]), how="outer").rename(columns=LIVE_COLUMNS)
    new["source"] = mag["source"].reindex(new.index).fillna(wind["source"].reindex(new.index)).astype(str)
    new["received"] = received
    new.index.name = "time"
    old = pd.read_parquet(path) if Path(path).exists() else new.iloc[:0]
    both = pd.concat([old, new])
    first_seen = both.groupby(level=0)["received"].min()           # keep the first receipt time ...
    buf = both[~both.index.duplicated(keep="last")].sort_index()     # ... and NOAA's newest values
    buf["received"] = first_seen
    buf = buf[buf.index > buf.index.max() - BUFFER_KEEP]
    tmp = Path(path).with_suffix(".tmp")
    buf.to_parquet(tmp)
    tmp.replace(path)                     # atomic: a crash never leaves a half-written buffer
    return buf


def longest_gap(buf, hours=24):
    """Longest run of minutes without Bz or speed in the last `hours` (issue #4: none over 10 min in 24 h)."""
    t = buf.index.max()
    grid = pd.date_range(t - pd.Timedelta(hours=hours) + pd.Timedelta(minutes=1), t, freq="min")
    ok = buf.reindex(grid)[["bz_gsm", "speed"]].notna().all(axis=1).to_numpy()
    run = best = 0
    for v in ok:
        run = 0 if v else run + 1
        best = max(best, run)
    return best


def fetch_kp():
    import requests
    kp = pd.DataFrame(requests.get(f"{NOAA}/products/noaa-planetary-k-index.json", timeout=30).json())
    return pd.Series(kp["Kp"].astype(float).to_numpy(), index=pd.to_datetime(kp["time_tag"]).dt.tz_localize("UTC"))


def fetch_live(path=BUFFER):
    """Ring buffer updated with the newest NOAA minutes (numeric columns) and planetary Kp."""
    buf = update_buffer(path)
    return buf[list(LIVE_COLUMNS.values())], fetch_kp()


def record(path=BUFFER, every_s=60):
    """Alex's loop from fetch_dscovr.ipynb without the plot: update the buffer every minute.

    The dashboard records only while a browser has it open; this loop records without one."""
    import time
    import requests
    while True:
        try:
            buf = update_buffer(path)
            print(f"{pd.Timestamp.now(tz='UTC'):%H:%M:%S} {len(buf)} minutes, newest {buf.index.max():%H:%M}, "
                  f"longest gap 24 h: {longest_gap(buf)} min", flush=True)
        except requests.RequestException as e:      # NOAA down: keep the buffer, try again next minute
            print(f"NOAA not reachable: {e}", flush=True)
        time.sleep(every_s)


def to_earth(l1):
    """Shift each L1 minute by distance / speed to its arrival at the bow shock, then put it on a 1-minute grid.

    The delay uses a trailing 30-min median speed: with the raw speed, minute-to-minute noise
    squeezes and stretches the time axis and leaves empty grid minutes (34 of 180 on 4 Dec 2026)."""
    l1 = l1.reindex(pd.date_range(l1.index.min(), l1.index.max(), freq="min"))   # missing L1 minutes stay NaN rows
    speed = l1["speed"].rolling(30, min_periods=1).median().ffill(limit=10)
    ok = speed.notna() & (speed > 0)
    delay = pd.to_timedelta((L1_TO_BOW_SHOCK_KM / speed[ok]).to_numpy(), unit="s")
    shifted = l1[ok].set_axis(l1.index[ok] + delay).sort_index()
    shifted = shifted[~shifted.index.duplicated(keep="last")]
    grid = pd.date_range(shifted.index.min().ceil("min"), shifted.index.max().floor("min"), freq="min")
    return shifted.reindex(grid, method="nearest", tolerance=pd.Timedelta(seconds=40))[RAW_CHANNELS]


def schedule(last_minute):
    """Latest scheduled issue minute (02, 05, ..., 23 UTC) not after the newest shifted minute, and its target block."""
    issue = (last_minute - pd.Timedelta(hours=2)).floor("3h") + pd.Timedelta(hours=2)
    return issue, issue + pd.Timedelta(hours=1)


def live_forecast(ens, l1, kp, now=None):
    """Forecast from live data: window of the 180 shifted minutes ending at the scheduled issue minute."""
    now = pd.Timestamp.now(tz="UTC") if now is None else now
    earth = to_earth(l1)
    issue, target = schedule(earth.dropna(how="all").index.max())
    window = earth.reindex(pd.date_range(issue - pd.Timedelta(minutes=WINDOW - 1), issue, freq="min"))
    last_block = target - pd.Timedelta(hours=6)               # last completed block at issue time (notebook 03)
    last_kp = kp.get(last_block, np.nan)
    kp_note = "" if np.isfinite(last_kp) else "Kp of the last completed block not published yet; newest value used."
    if not np.isfinite(last_kp):
        last_kp = float(kp[kp.index <= last_block].iloc[-1])
    f = predict(ens, window.to_numpy()[None], [last_kp], [target])
    return {**{k: v[0] for k, v in f.items()}, "issue": issue, "target": target, "now": now, "last_kp": last_kp,
            "kp_note": kp_note, "window": window, "earth": earth, "l1_last": l1.dropna(how="all").index.max(),
            "joint_minutes": int(np.isfinite(window[["bz_gsm", "speed", "density"]]).all(axis=1).sum())}


def selfcheck_live():
    """Offline check of the time shift and the schedule with synthetic data."""
    t = pd.date_range("2026-12-04 10:00", periods=240, freq="min", tz="UTC")
    l1 = pd.DataFrame({"bz_gsm": -5.0, "speed": 400.0, "density": 5.0, "by_gsm": 1.0, "b_mag": 6.0}, index=t)
    earth = to_earth(l1)
    lag = (earth.index[0] - t[0]).total_seconds() / 60
    assert 59 <= lag <= 60, lag                               # 1.42e6 km / 400 km/s = 59.2 min
    assert schedule(pd.Timestamp("2026-12-04 14:59", tz="UTC"))[0] == pd.Timestamp("2026-12-04 14:00", tz="UTC")
    assert schedule(pd.Timestamp("2026-12-04 01:30", tz="UTC"))[0] == pd.Timestamp("2026-12-03 23:00", tz="UTC")
    print(f"time shift at 400 km/s: {lag:.0f} min; schedule ok")


def selfcheck():
    """Carry-forward equals notebook 03; GRU test RMSE 2021-2025 is 0.7704 (notebook 07 with SAITS: 0.7707)."""
    ens = load_ensemble()
    a, rows = load_split("test")
    assert np.array_equal(carry_policy(a["raw"][:, :, :3]), a["carry"], equal_nan=True), "carry policy differs"
    sel = (rows["evaluation_period"].astype(str) == "test_2021_2025").to_numpy()
    f = predict(ens, a["raw"][sel], rows["last_kp"].to_numpy()[sel], rows["target_block_utc"][sel])
    rmse = float(np.sqrt(np.mean((f["kp"] - rows["target_kp"].to_numpy()[sel]) ** 2)))
    print(f"GRU ensemble: test 2021-2025, {sel.sum()} forecasts, RMSE {rmse:.4f}")
    assert abs(rmse - 0.7704) < 0.0005, "GRU test RMSE is not 0.7704"


def selfcheck_buffer():
    """Offline check of the merge rules with a fake fetch: dedupe, first receipt time kept, newest values kept."""
    import tempfile
    global fetch
    real = fetch
    t = pd.date_range("2026-12-04 10:00", periods=3, freq="min", tz="UTC")

    def fake(values):
        def f(product):
            return pd.DataFrame({"bz_gsm": values, "by_gsm": 1.0, "bt": 6.0, "proton_speed": 400.0, "proton_density": 5.0,
                              "proton_temperature": 1e5, "source": "SOLAR1"}, index=t)
        return f
    try:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "b.parquet"
            fetch = fake([-1.0, -2.0, -3.0])
            update_buffer(p, pd.Timestamp("2026-12-04 10:05", tz="UTC"))
            fetch = fake([-1.0, -2.0, -9.0])      # NOAA revised the last minute
            buf = update_buffer(p, pd.Timestamp("2026-12-04 10:06", tz="UTC"))
    finally:
        fetch = real
    assert len(buf) == 3 and buf["bz_gsm"].iloc[-1] == -9.0
    assert (buf["received"] == pd.Timestamp("2026-12-04 10:05", tz="UTC")).all()
    assert longest_gap(buf.drop(t[1]), hours=1) == 57   # 60-min window: 57 empty minutes before 10:00, then 1 gap
    print("ring buffer ok")


if __name__ == "__main__":
    import sys
    if "--record" in sys.argv:
        record()
    selfcheck_live()
    selfcheck_buffer()
    selfcheck_lgbm()
    selfcheck()
