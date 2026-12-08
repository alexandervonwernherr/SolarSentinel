"""Solar wind scenarios for the what-if lab.

A scenario is a 180-minute window at the bow shock: a steady background, then, in the last
minutes, a new regime (for example the arrival of a coronal mass ejection). Small, fixed
fluctuations make the series look like real 1-minute data; they are the same every time.
Every scenario is forecast by the same GRU seed ensemble, warning rule and interval as the
live forecast; the figures compare it with a baseline scenario, show the three members, the
forecast over a grid of Bz and speed (3-D surface) and the share of every input (waterfall).
"""
from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np
import plotly.graph_objects as go

from . import model, theme

BX_NT = 2.0                       # constant Bx, only enters |B|


@dataclass
class Scenario:
    bz_before: float = 1.0        # nT, GSM
    bz_after: float = 1.0
    minutes_after: int = 0        # length of the new regime at the end of the window
    speed_before: float = 400.0   # km/s
    speed_after: float = 400.0
    density_before: float = 5.0   # cm^-3
    density_after: float = 5.0
    by: float = 2.0               # nT, GSM
    last_kp: float = 1.667        # Kp of the last completed block
    fluctuations: bool = True

    def as_dict(self):
        return asdict(self)


PRESETS = {
    "Quiet solar wind": Scenario(bz_before=1.0, bz_after=1.0, minutes_after=0, speed_before=380, speed_after=380,
                                 density_before=5, density_after=5, by=2.0, last_kp=1.0),
    "Fast stream, northward field": Scenario(bz_before=2.0, bz_after=8.0, minutes_after=150, speed_before=450,
                                             speed_after=720, density_before=4, density_after=6, by=3.0,
                                             last_kp=2.0),
    "Fast stream, fluctuating field": Scenario(bz_before=-1.0, bz_after=-4.0, minutes_after=150, speed_before=450,
                                               speed_after=680, density_before=4, density_after=5, by=4.0,
                                               last_kp=3.0),
    "CME arrival, southward field": Scenario(bz_before=0.0, bz_after=-18.0, minutes_after=120, speed_before=420,
                                             speed_after=700, density_before=6, density_after=20, by=6.0,
                                             last_kp=2.333),
    "Extreme storm, like May 2024": Scenario(bz_before=-10.0, bz_after=-45.0, minutes_after=150, speed_before=650,
                                             speed_after=800, density_before=15, density_after=30, by=10.0,
                                             last_kp=6.0),
}


def build_window(s: Scenario):
    """raw (1, 180, 5) in model.RAW_CHANNELS order; no gaps."""
    t = np.arange(model.WINDOW)
    after = t >= model.WINDOW - int(s.minutes_after)
    bz = np.where(after, s.bz_after, s.bz_before).astype(np.float64)
    v = np.where(after, s.speed_after, s.speed_before).astype(np.float64)
    n = np.where(after, s.density_after, s.density_before).astype(np.float64)
    by = np.full(model.WINDOW, float(s.by))
    if s.fluctuations:
        rng = np.random.default_rng(20261207)
        bz = bz + rng.normal(0, 0.6 + 0.08 * np.abs(bz), model.WINDOW)
        by = by + rng.normal(0, 0.6 + 0.08 * np.abs(by), model.WINDOW)
        v = v * (1 + rng.normal(0, 0.006, model.WINDOW))
        n = n * np.exp(rng.normal(0, 0.06, model.WINDOW))
    b = np.sqrt(bz ** 2 + by ** 2 + BX_NT ** 2)
    return np.stack([bz, v, np.maximum(n, 0.05), by, b], axis=1)[None]


def modify_window(raw, filled=None, bz_factor=1.0, speed_offset=0.0, density_factor=1.0):
    """A real window with Bz scaled (a negative factor flips its sign), speed shifted and density scaled.
    |B| is recomputed so that it stays consistent with the changed Bz. If the gap-filled policy channels
    are given, the same change is applied to them. Returns raw, or (raw, filled)."""
    raw = np.array(raw, dtype=np.float64, copy=True)
    i = {c: model.RAW_CHANNELS.index(c) for c in model.RAW_CHANNELS}
    bz_old = raw[:, :, i["bz_gsm"]].copy()
    raw[:, :, i["bz_gsm"]] = bz_old * bz_factor
    raw[:, :, i["speed"]] = np.maximum(raw[:, :, i["speed"]] + speed_offset, 200.0)
    raw[:, :, i["density"]] = raw[:, :, i["density"]] * density_factor
    rest = np.maximum(raw[:, :, i["b_mag"]] ** 2 - bz_old ** 2, 0.0)
    raw[:, :, i["b_mag"]] = np.sqrt(rest + raw[:, :, i["bz_gsm"]] ** 2)
    if filled is None:
        return raw
    filled = np.array(filled, dtype=np.float64, copy=True)
    p = {c: model.POLICY_CHANNELS.index(c) for c in model.POLICY_CHANNELS}
    filled[:, :, p["bz_gsm"]] *= bz_factor
    filled[:, :, p["speed"]] = np.maximum(filled[:, :, p["speed"]] + speed_offset, 200.0)
    filled[:, :, p["density"]] *= density_factor
    observed = np.isfinite(raw[:, :, :len(model.POLICY_CHANNELS)])
    filled[observed] = raw[:, :, :len(model.POLICY_CHANNELS)][observed]     # observed minutes stay identical
    return raw, filled


def window_summary(raw):
    """The quantities the reference ranges describe, for one window (3-hour statistics)."""
    w = np.asarray(raw, dtype=np.float64)[0]
    bz, v, n, by, b = (w[:, model.RAW_CHANNELS.index(c)] for c in model.RAW_CHANNELS)
    return {"bz_gsm_min_3h": np.nanmin(bz), "bz_gsm_mean_3h": np.nanmean(bz), "speed_mean_3h": np.nanmean(v),
            "speed_max_3h": np.nanmax(v), "density_mean_3h": np.nanmean(n), "density_max_3h": np.nanmax(n),
            "b_mag_max_3h": np.nanmax(b), "by_gsm_mean_3h": np.nanmean(by),
            "bz_gsm_minutes_south_3h": float(np.sum(bz < 0))}


def outside_experience(summary, reference, last_kp):
    """Quantities outside what the model saw in the training years (beyond min/max or the 0.1-99.9% range)."""
    notes = []
    values = {**summary, "kp_last_completed_block": last_kp}
    for name, value in values.items():
        r = reference["features"].get(name)
        if r is None or not np.isfinite(value):
            continue
        q_lo, q_hi = r["quantiles"][0], r["quantiles"][-1]
        if value < r["min"] or value > r["max"]:
            notes.append((2, f"{r['label']}: {value:,.1f} lies outside everything the model has seen "
                             f"({r['min']:,.1f} to {r['max']:,.1f})"))
        elif value < q_lo or value > q_hi:
            notes.append((1, f"{r['label']}: {value:,.1f} is rarer than 1 in 1,000 training forecasts "
                             f"(0.1-99.9% range {q_lo:,.1f} to {q_hi:,.1f})"))
    return sorted(notes, reverse=True)


def filled_for(raw):
    """Gap filling for a window without gaps: the policy channels as they are."""
    return np.asarray(raw, dtype=np.float64)[:, :, :len(model.POLICY_CHANNELS)].copy()


def forecast(ensemble, rules, raw, last_kp, target_block, filled=None):
    """Forecast of one window: ensemble Kp, quantiles, interval, warning and the three members."""
    raw = np.asarray(raw, dtype=np.float64)
    filled = filled_for(raw) if filled is None else np.asarray(filled, dtype=np.float64)
    values, masks = model.build_inputs(raw, filled)
    static = model.static_inputs([last_kp], [target_block])
    mean, members = ensemble.predict(values, masks, static)
    warning, lo, hi = rules.apply(mean)
    return {"kp": float(mean["kp"][0]), "q10": float(mean["q10"][0]), "q50": float(mean["q50"][0]),
            "q90": float(mean["q90"][0]), "storm_probability": float(mean["storm_probability"][0]),
            "lo": float(lo[0]), "hi": float(hi[0]), "warning": bool(warning[0]),
            "members": {seed: {k: float(members[seed][k][0]) for k in ("kp", "q10", "q90")} for seed in members}}


def sensitivity_grid(ensemble, s: Scenario, target_block, bz_values, speed_values):
    """Forecast Kp for every Bz and speed of the new regime (other settings of the scenario kept);
    (len(bz_values), len(speed_values)) array."""
    windows = []
    for bz in bz_values:
        for v in speed_values:
            windows.append(build_window(Scenario(**{**s.as_dict(), "bz_after": float(bz), "speed_after": float(v),
                                                    "minutes_after": max(int(s.minutes_after), 60)}))[0])
    raw = np.stack(windows)
    values, masks = model.build_inputs(raw, filled_for(raw))
    static = model.static_inputs([s.last_kp] * len(raw), [target_block] * len(raw))
    kp = ensemble.predict(values, masks, static)[0]["kp"]
    return np.asarray(kp, dtype=np.float64).reshape(len(bz_values), len(speed_values))


def compare_figure(base, scen, labels=("baseline", "your scenario"), title=None):
    """Baseline against scenario: forecast Kp with 80% interval, 10-90% range and the three members."""
    figure = go.Figure()
    figure.add_hrect(y0=14 / 3, y1=9.4, fillcolor="rgba(198, 40, 40, 0.05)", line_width=0, layer="below")
    figure.add_hline(y=14 / 3, line=dict(color=theme.WARNING, width=1.5, dash="dot"))
    figure.add_annotation(x=1, xref="paper", xanchor="right", y=14 / 3, yanchor="bottom", showarrow=False,
                          text="storm level (Kp 5−)", font=dict(color=theme.WARNING, size=12))
    colours = ("#8a8f9c", theme.GRU)
    for i, (f, label, colour) in enumerate(zip((base, scen), labels, colours)):
        figure.add_trace(go.Bar(x=[label], y=[f["kp"]], width=0.42, marker=dict(color=theme.kp_colour(f["kp"]),
                                line=dict(color=theme.INK, width=1.4)), showlegend=False,
                                error_y=dict(type="data", symmetric=False, array=[f["hi"] - f["kp"]],
                                             arrayminus=[f["kp"] - f["lo"]], color=theme.INK, thickness=2.2, width=10),
                                hovertemplate=f"{label}: Kp %{{y:.2f}} (80% interval {f['lo']:.2f}–{f['hi']:.2f})"
                                              "<extra></extra>"))
        figure.add_annotation(x=label, y=f["hi"], yshift=8, yanchor="bottom", showarrow=False,
                              text=f"<b>Kp {f['kp']:.2f}</b>" + (" · storm warning" if f["warning"] else ""),
                              font=dict(size=14, color=theme.WARNING if f["warning"] else theme.INK))
        seeds = list(f["members"])
        figure.add_trace(go.Scatter(x=[label] * len(seeds), y=[f["members"][s]["kp"] for s in seeds], mode="markers",
                                    marker=dict(size=11, symbol="circle-open", color=theme.INK, line=dict(width=2.2)),
                                    name="the three GRU members", showlegend=i == 1,
                                    customdata=seeds, hovertemplate="member seed %{customdata}: Kp %{y:.2f}<extra></extra>"))
    figure.update_layout(
        title=title or "<b>Baseline against your scenario</b>: forecast Kp with 80% interval and the three members",
        width=1000, height=480, margin=dict(l=20, r=30, t=70, b=110), bargap=0.4,
        yaxis=dict(title="Kp", range=[0, 9.6], dtick=1), xaxis=dict(showgrid=False, tickfont=dict(size=14)),
        legend=dict(orientation="h", x=0, xanchor="left", y=-0.12, yanchor="top"))
    figure.add_annotation(text="Bar: ensemble forecast (colour on the Kp scale); whisker: 80% interval; "
                               "open circles: the three members (seeds 43, 143, 243).",
                          xref="paper", yref="paper", x=0, xanchor="left", y=0, yanchor="top", yshift=-72,
                          showarrow=False, align="left", font=dict(size=12, color=theme.MUTED))
    return figure


def member_fan(base, scen, labels=("baseline", "your scenario"), title=None):
    """The 10-90% range of each member and of the ensemble, for baseline and scenario side by side."""
    figure = go.Figure()
    rows = []
    for f, label in zip((base, scen), labels):
        for seed in f["members"]:
            rows.append((f"{label}: member {seed}", f["members"][seed], "#5f6573"))
        rows.append((f"{label}: ensemble", {"kp": f["kp"], "q10": f["q10"], "q90": f["q90"]},
                     theme.GRU if label == labels[1] else "#3b4050"))
    for name, m, colour in rows:
        figure.add_trace(go.Scatter(x=[m["q10"], m["q90"]], y=[name, name], mode="lines",
                                    line=dict(color=colour, width=6), opacity=0.45, showlegend=False,
                                    hoverinfo="skip"))
        figure.add_trace(go.Scatter(x=[m["kp"]], y=[name], mode="markers", showlegend=False,
                                    marker=dict(size=13, color=colour, line=dict(color="white", width=1.5)),
                                    hovertemplate=f"{name}: Kp %{{x:.2f}} (10–90% {m['q10']:.2f}–{m['q90']:.2f})"
                                                  "<extra></extra>"))
    figure.add_vline(x=14 / 3, line=dict(color=theme.WARNING, width=1.5, dash="dot"))
    figure.update_layout(
        title=title or "<b>Member fan</b>: forecast and 10–90% range of every member and of the ensemble",
        width=1000, height=150 + 38 * len(rows), margin=dict(l=20, r=30, t=70, b=100),
        xaxis=dict(title="Kp (dotted: storm level, Kp 5−)", range=[0, 9.3], dtick=1),
        yaxis=dict(autorange="reversed", showgrid=False))
    figure.add_annotation(text="Dot: forecast Kp; bar: from the 10% to the 90% quantile.<br>Close members mean the "
                               "networks agree; a wide spread means the scenario is uncertain for the model.",
                          xref="paper", yref="paper", x=0, xanchor="left", y=0, yanchor="top", yshift=-58,
                          showarrow=False, align="left", font=dict(size=12, color=theme.MUTED))
    return figure


def surface_3d(bz_values, speed_values, kp, current=None, title=None):
    """Interactive 3-D surface of the forecast Kp over Bz and speed of the new regime, with the storm
    level as a plane and the current scenario as a marker on the surface."""
    figure = go.Figure(go.Surface(
        x=speed_values, y=bz_values, z=kp, cmin=0, cmax=9, colorscale=theme.KP_SCALE,
        colorbar=dict(title=dict(text="forecast<br>Kp", side="top"), tickvals=list(range(10)), len=0.7, thickness=16),
        contours=dict(z=dict(show=True, start=14 / 3, end=14 / 3, size=1, color=theme.WARNING, width=6)),
        hovertemplate="speed %{x:.0f} km/s<br>Bz %{y:.1f} nT<br>forecast Kp %{z:.2f}<extra></extra>",
        lighting=dict(ambient=0.75, diffuse=0.6, specular=0.15), name="forecast Kp"))
    sx, _ = np.meshgrid(speed_values, bz_values)
    figure.add_trace(go.Surface(x=speed_values, y=bz_values, z=np.full_like(sx, 14 / 3, dtype=float), showscale=False,
                                colorscale=[[0, "rgba(198,40,40,0.15)"], [1, "rgba(198,40,40,0.15)"]], opacity=0.25,
                                hoverinfo="skip", name="storm level (Kp 5−)"))
    if current is not None:
        speed, bz, value = current
        figure.add_trace(go.Scatter3d(x=[speed, speed], y=[bz, bz], z=[0, value], mode="lines",
                                      line=dict(color=theme.GRU, width=6), hoverinfo="skip", showlegend=False))
        figure.add_trace(go.Scatter3d(x=[speed], y=[bz], z=[value + 0.2], mode="markers+text",
                                      text=[f"your scenario: Kp {value:.2f}"], textposition="top center",
                                      textfont=dict(size=14, color=theme.INK),
                                      marker=dict(size=10, color=theme.GRU, line=dict(color="white", width=2)),
                                      name="your scenario", hovertemplate="your scenario: Kp %{z:.2f}<extra></extra>"))
    axis = dict(backgroundcolor="#f7f8fa", gridcolor="#d5d9e0", showbackground=True, tickfont=dict(size=12, color=theme.INK))
    figure.update_layout(
        title=title or "<b>Sensitivity surface</b>: forecast Kp for every Bz and speed of the new regime",
        width=1150, height=760, margin=dict(l=10, r=10, t=60, b=10),
        scene=dict(xaxis=dict(title="speed (km/s)", **axis), yaxis=dict(title="Bz (nT, GSM)", **axis),
                   zaxis=dict(title="forecast Kp", range=[0, 9], **axis),
                   camera=dict(eye=dict(x=-1.45, y=1.75, z=0.8), center=dict(x=0, y=0, z=-0.15)),
                   aspectmode="manual", aspectratio=dict(x=1.15, y=1.15, z=0.85)),
        legend=dict(orientation="h", x=0, xanchor="left", y=0.02, yanchor="bottom"))
    figure.add_annotation(text="Drag to rotate, scroll to zoom. Red line on the surface and red plane: storm level "
                               "(Kp 5−). Southward Bz (negative) and high speed raise the forecast.",
                          xref="paper", yref="paper", x=0, xanchor="left", y=0.96, yanchor="top", showarrow=False,
                          align="left", font=dict(size=12, color=theme.MUTED))
    return figure


def input_overlay(raw_base, raw_scen, quantity="bz_gsm", labels=("baseline", "your scenario"), title=None):
    """One quantity of the 3-hour input window: baseline against scenario."""
    names = {"bz_gsm": ("Bz (north-south field)", "nT"), "speed": ("speed", "km/s"), "density": ("density", "cm⁻³"),
             "by_gsm": ("By (east-west field)", "nT"), "b_mag": ("|B| (field strength)", "nT")}
    name, unit = names[quantity]
    c = model.RAW_CHANNELS.index(quantity)
    minutes = np.arange(-model.WINDOW + 1, 1)
    figure = go.Figure()
    for raw, label, colour, dash in ((raw_base, labels[0], "#6b7080", "dot"), (raw_scen, labels[1], theme.GRU, "solid")):
        figure.add_trace(go.Scatter(x=minutes, y=np.asarray(raw)[0, :, c], mode="lines", name=label,
                                    line=dict(color=colour, width=2.4, dash=dash),
                                    hovertemplate=f"{label}, %{{x}} min: %{{y:.1f}} {unit}<extra></extra>"))
    if quantity == "bz_gsm":
        figure.add_hline(y=0, line=dict(color="#8a8f9c", width=1))
    figure.update_layout(
        title=title or f"<b>Input window</b>: {name}, baseline against your scenario",
        width=1000, height=400, margin=dict(l=20, r=30, t=70, b=100),
        xaxis=dict(title="minutes before the forecast is issued", range=[-model.WINDOW, 0]),
        yaxis=dict(title=f"{name} ({unit})"),
        legend=dict(orientation="h", x=0, xanchor="left", y=-0.25, yanchor="top"))
    return figure
