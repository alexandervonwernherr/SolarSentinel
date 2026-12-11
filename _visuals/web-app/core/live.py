"""Real-time inputs for the live forecast: NOAA SWPC solar wind at L1 and the GFZ Kp nowcast.

The model was trained on OMNI data, which are time-shifted from the spacecraft at L1 to
Earth's bow shock nose. Real-time data are measured at L1, so they are shifted here in the
same way (flat phase front, ballistic delay from each minute's speed) before the model
sees them. Everything after that uses the shared functions of core.model.
"""
from __future__ import annotations

import io

import numpy as np
import pandas as pd
import requests

from . import model

NOAA_RTSW = "https://services.swpc.noaa.gov/json/rtsw"
GFZ_NOWCAST = "https://kp.gfz.de/app/files/Kp_ap_nowcast.txt"
EARTH_RADIUS_KM = 6371.2
BOW_SHOCK_RE = 13.0               # typical bow shock nose distance (OMNI shifts to the bow shock nose)
TIMEOUT_S = 20
SPEED_GAP_LIMIT_MIN = 30          # a magnetic-field minute is shifted with the speed at most 30 min away
DELAY_SMOOTHING_MIN = 15         # running median of the speed used for the delay
MAX_ARRIVAL_STEP_MIN = 2.5        # interpolate only between shifted measurements at most 2.5 min apart
MAG_COLUMNS = {"bz_gsm": "bz_gsm", "by_gsm": "by_gsm", "bt": "b_mag"}
WIND_COLUMNS = {"proton_speed": "speed", "proton_density": "density"}


class LiveDataError(RuntimeError):
    """A live data source is unreachable or delivered something unexpected."""


def _get(url, session=None):
    try:
        response = (session or requests).get(url, timeout=TIMEOUT_S)
        response.raise_for_status()
        return response
    except requests.RequestException as error:
        raise LiveDataError(f"{url} is not reachable: {error}") from error


def parse_rtsw(records, columns):
    """Active-spacecraft rows of an RTSW 1-minute product, one row per minute (UTC index)."""
    if not isinstance(records, list) or not records or not isinstance(records[0], dict):
        raise LiveDataError("Unexpected RTSW layout: expected a list of records.")
    needed = {"time_tag", "active", "source", *columns}
    missing = needed - set(records[0])
    if missing:
        raise LiveDataError(f"RTSW records lack the fields {sorted(missing)}.")
    frame = pd.DataFrame.from_records(records, columns=sorted(needed))
    frame = frame[frame["active"].astype(bool)]
    if frame.empty:
        raise LiveDataError("No record of the active spacecraft.")
    frame["time"] = pd.to_datetime(frame["time_tag"], utc=True).dt.floor("min")
    values = frame[list(columns)].apply(pd.to_numeric, errors="coerce").rename(columns=columns)
    values["time"], values["source"] = frame["time"].to_numpy(), frame["source"].to_numpy()
    sources = values.groupby("time")["source"].last()
    out = values.drop(columns="source").groupby("time").mean()
    out["source"] = sources
    return out.sort_index()


def parse_ephemerides(records):
    """Latest GSE x position (km) of the active spacecraft."""
    frame = pd.DataFrame.from_records(records)
    if not {"time_tag", "active", "source", "x_gse"} <= set(frame.columns):
        raise LiveDataError("Unexpected RTSW ephemerides layout.")
    frame = frame[frame["active"].astype(bool)].dropna(subset=["x_gse"])
    if frame.empty:
        raise LiveDataError("No position of the active spacecraft.")
    last = frame.sort_values("time_tag").iloc[-1]
    x_km = float(last["x_gse"])
    if not 1.0e6 < x_km < 2.0e6:
        raise LiveDataError(f"The active spacecraft is not near L1 (x = {x_km:,.0f} km).")
    return {"x_gse_km": x_km, "source": str(last["source"]), "time_utc": pd.Timestamp(last["time_tag"], tz="UTC")}


def fetch_l1(session=None):
    """Latest ~24 h of 1-minute solar wind of the active spacecraft at L1, and its position."""
    mag = parse_rtsw(_get(f"{NOAA_RTSW}/rtsw_mag_1m.json", session).json(), MAG_COLUMNS)
    wind = parse_rtsw(_get(f"{NOAA_RTSW}/rtsw_wind_1m.json", session).json(), WIND_COLUMNS)
    position = parse_ephemerides(_get(f"{NOAA_RTSW}/rtsw_ephemerides_1h.json", session).json())
    l1 = mag.drop(columns="source").join(wind.drop(columns="source"), how="outer")
    l1["source"] = mag["source"].combine_first(wind["source"])
    for column in ["speed", "density", "b_mag"]:
        bad = l1[column] < (1e-6 if column == "speed" else 0)
        l1.loc[bad, column] = np.nan                     # physically impossible values count as missing
    return l1, position


def propagate_to_bow_shock(l1, x_gse_km):
    """Shift each L1 minute to the bow shock nose: delay = (x_L1 - x_bow_shock) / V.

    Because the delay changes with speed, shifted minutes do not land exactly on whole
    minutes. Each channel is therefore interpolated linearly from its shifted measurements
    to the 1-minute grid, but only between two measurements that are at most
    MAX_ARRIVAL_STEP_MIN apart: real data gaps stay missing, nothing is invented.
    Returns the shifted 1-minute frame and the delay of every L1 minute in minutes.
    """
    distance_km = x_gse_km - BOW_SHOCK_RE * EARTH_RADIUS_KM
    speed = l1["speed"].interpolate(method="time", limit=SPEED_GAP_LIMIT_MIN, limit_area="inside")
    speed = speed.ffill(limit=SPEED_GAP_LIMIT_MIN).bfill(limit=SPEED_GAP_LIMIT_MIN)
    # A running median keeps minute-to-minute speed noise out of the delay, so the shifted
    # minutes keep their order and spacing (as in OMNI, the delay varies smoothly).
    speed = speed.rolling(f"{DELAY_SMOOTHING_MIN}min", center=True, min_periods=1).median()
    delay_min = (distance_km / speed / 60.0).dropna()
    arrival = (delay_min.index + pd.to_timedelta(delay_min.to_numpy(), unit="min"))
    order = np.argsort(arrival.asi8, kind="stable")
    arrival_min = (arrival.asi8[order] - arrival.asi8[order].min()) / 60e9   # minutes since the first arrival
    grid = pd.date_range(arrival.min().ceil("min"), arrival.max().floor("min"), freq="min")
    grid_min = (grid.asi8 - arrival.asi8[order].min()) / 60e9
    shifted = pd.DataFrame(index=grid)
    for channel in model.RAW_CHANNELS:
        values = l1[channel].reindex(delay_min.index).to_numpy(dtype=np.float64)[order]
        ok = np.isfinite(values)
        t, v = arrival_min[ok], values[ok]
        if len(t) < 2:
            shifted[channel] = np.nan
            continue
        right = np.clip(np.searchsorted(t, grid_min, side="left"), 1, len(t) - 1)
        left = right - 1
        close = (t[right] - t[left] <= MAX_ARRIVAL_STEP_MIN) & (grid_min >= t[left]) & (grid_min <= t[right])
        exact = np.isclose(t[np.clip(np.searchsorted(t, grid_min), 0, len(t) - 1)], grid_min)
        interpolated = np.interp(grid_min, t, v)
        shifted[channel] = np.where(close | exact, interpolated, np.nan)
    return shifted, delay_min


def parse_gfz_nowcast(text):
    """Kp of each 3-hour block (start time, UTC) from GFZ's Kp_ap_nowcast.txt; -1 means not yet available."""
    lines = [line for line in text.splitlines() if line.strip() and not line.startswith("#")]
    if not lines:
        raise LiveDataError("The GFZ nowcast file holds no data line.")
    frame = pd.read_csv(io.StringIO("\n".join(lines)), sep=r"\s+", header=None,
                        names=["year", "month", "day", "hour", "hour_mid", "days", "days_mid", "kp", "ap", "definitive"])
    if not frame["hour"].isin([0.0, 3.0, 6.0, 9.0, 12.0, 15.0, 18.0, 21.0]).all():
        raise LiveDataError("The GFZ nowcast file has an unexpected layout.")
    start = pd.to_datetime(frame[["year", "month", "day"]]).dt.tz_localize("UTC") + pd.to_timedelta(frame["hour"], unit="h")
    kp = frame["kp"].where(frame["kp"] >= 0).to_numpy()
    if not ((kp[np.isfinite(kp)] >= 0) & (kp[np.isfinite(kp)] <= 9)).all():
        raise LiveDataError("The GFZ nowcast holds Kp values outside 0-9.")
    return pd.Series(kp, index=pd.DatetimeIndex(start, name="block_start_utc"), name="kp")


def fetch_kp_nowcast(session=None):
    return parse_gfz_nowcast(_get(GFZ_NOWCAST, session).text)


def latest_target_block(bow_shock):
    """Latest target block whose issue minute (60 min before its start) is covered by the data."""
    last = bow_shock.dropna(how="all").index.max()
    return (last + pd.Timedelta(minutes=60)).floor("3h")


def build_window(bow_shock, kp_nowcast, target_block):
    """Model inputs for one target block, with everything the page needs to explain them."""
    target_block = pd.Timestamp(target_block)
    issue = target_block - pd.Timedelta(minutes=60)
    minutes = pd.date_range(issue - pd.Timedelta(minutes=model.WINDOW - 1), issue, freq="min")
    raw = bow_shock.reindex(minutes)[list(model.RAW_CHANNELS)].to_numpy(dtype=np.float64)[None]
    filled = model.fill_gaps_carry(raw)
    avail = {k: v[0] for k, v in model.availability(raw).items()}
    last_block = target_block - pd.Timedelta(hours=6)          # last block completed before the issue minute
    last_kp = float(kp_nowcast.get(last_block, np.nan))
    reasons = []
    if not avail["eligible"]:
        reasons.append(f"only {int(avail['joint_observed_minutes'])} of {model.MIN_JOINT_MINUTES} required minutes "
                       "with all five solar-wind channels, or none in the last 5 minutes")
    if not np.isfinite(last_kp):
        reasons.append(f"the GFZ nowcast for the block starting {last_block:%d %b %H:%M} UTC is not yet available")
    return {"target_block_utc": target_block, "issue_minute_utc": issue, "last_completed_block_utc": last_block,
            "last_kp": last_kp, "raw": raw, "filled": filled, "minutes": minutes,
            "static": model.static_inputs([last_kp if np.isfinite(last_kp) else 0.0], [target_block]),
            "joint_observed_minutes": int(avail["joint_observed_minutes"]),
            "joint_age_minutes": float(avail["joint_age_minutes"]),
            "can_forecast": not reasons, "reasons": reasons}


def recent_target_blocks(bow_shock, hours=24):
    """Target blocks of the last hours whose 180-minute window lies inside the shifted data."""
    first = bow_shock.dropna(how="all").index.min()
    latest = latest_target_block(bow_shock)
    blocks = pd.date_range(latest - pd.Timedelta(hours=hours), latest, freq="3h")
    return [b for b in blocks if b - pd.Timedelta(minutes=60 + model.WINDOW - 1) >= first]


def forecast(ensemble, windows, apply_rules):
    """Ensemble forecasts with warning and interval for the windows that may be issued."""
    ready = [w for w in windows if w["can_forecast"]]
    if not ready:
        return []
    raw = np.concatenate([w["raw"] for w in ready])
    filled = np.concatenate([w["filled"] for w in ready])
    static = np.concatenate([w["static"] for w in ready])
    values, masks = model.build_inputs(raw, filled)
    mean, members = ensemble.predict(values, masks, static)
    warning, lo, hi = apply_rules(mean)
    out = []
    for i, w in enumerate(ready):
        out.append({**{k: w[k] for k in ("target_block_utc", "issue_minute_utc", "last_kp", "joint_observed_minutes")},
                    **{k: float(v[i]) for k, v in mean.items()}, "interval_lo": float(lo[i]),
                    "interval_hi": float(hi[i]), "warning": bool(warning[i]),
                    "members_kp": {seed: float(members[seed]["kp"][i]) for seed in members}})
    return out
