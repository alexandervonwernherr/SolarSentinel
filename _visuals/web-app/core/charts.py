"""Plotly figures of the app. Every panel is its own figure (one quantity, one axis)."""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from . import theme
from .theme import GRID, GRU, INK, LGBM, MUTED, OBSERVED, PERSISTENCE, WARNING, WINDOW_FILL

STORM_KP = 14 / 3          # Kp 5- (NOAA G1)
BLOCK = pd.Timedelta(hours=3)


def _storm_line(fig):
    fig.add_hline(y=STORM_KP, line=dict(color=WARNING, width=1.2, dash="dash"),
                  annotation=dict(text="storm level (Kp 5−)", font=dict(size=11, color=WARNING),
                                  xanchor="left", x=0, yanchor="bottom"))


def kp_gauge(kp, lo, hi, title="Forecast Kp"):
    steps = [(0, 2.5), (2.5, 3.5), (3.5, 4.5), (4.5, 5.5), (5.5, 6.5), (6.5, 7.5), (7.5, 8.5), (8.5, 9)]
    fig = go.Figure(go.Indicator(
        mode="gauge+number", value=kp, number=dict(valueformat=".2f", font=dict(size=46, color=INK)),
        title=dict(text=title, font=dict(size=14, color=MUTED)),
        gauge=dict(axis=dict(range=[0, 9], tickvals=list(range(10)), tickcolor="#c9ccd5"),
                   bar=dict(color=INK, thickness=0.28),
                   steps=[dict(range=[a, b], color=theme.kp_colour((a + b) / 2)) for a, b in steps],
                   threshold=dict(line=dict(color=WARNING, width=3), thickness=0.9, value=STORM_KP))))
    fig.add_annotation(x=0.5, y=-0.13, xref="paper", yref="paper", showarrow=False, yanchor="top",
                       text=f"80% interval {lo:.2f} – {hi:.2f}", font=dict(size=13, color=MUTED))
    fig.update_layout(height=290, margin=dict(l=30, r=30, t=50, b=44))
    return fig


def kp_timeline(blocks, title, selected=None, show_lgbm=True, show_persistence=False, now=None, height=420):
    """Observed Kp (bars, light = low, dark = high) and forecasts per 3-hour block.

    blocks: DataFrame with target_block_utc and any of observed_kp, gru_kp, gru_interval_lo/hi,
    gru_warning, lgbm_kp, persistence_kp.
    """
    b = blocks.sort_values("target_block_utc")
    mid = b["target_block_utc"] + BLOCK / 2
    fig = go.Figure()
    if "observed_kp" in b and b["observed_kp"].notna().any():
        ok = b["observed_kp"].notna()
        fig.add_bar(x=mid[ok], y=b.loc[ok, "observed_kp"], width=BLOCK.total_seconds() * 1000 * 0.9,
                    marker=dict(color=[theme.kp_colour(v) for v in b.loc[ok, "observed_kp"]],
                                line=dict(color="rgba(31,36,48,.35)", width=0.6)),
                    name="observed Kp", hovertemplate="%{x|%d %b %H:%M} UTC<br>observed Kp %{y:.2f}<extra></extra>")
    if show_persistence and "persistence_kp" in b:
        fig.add_scatter(x=mid, y=b["persistence_kp"], mode="lines", line=dict(color=PERSISTENCE, width=1.6,
                        dash="dot", shape="hvh"), name="persistence (last completed block)",
                        hovertemplate="persistence %{y:.2f}<extra></extra>")
    if show_lgbm and "lgbm_kp" in b and b["lgbm_kp"].notna().any():
        fig.add_scatter(x=mid, y=b["lgbm_kp"], mode="markers", name="LightGBM (second opinion)",
                        marker=dict(symbol="diamond-open", size=9, color=LGBM, line=dict(width=2)),
                        hovertemplate="LightGBM %{y:.2f}<extra></extra>")
    if "gru_kp" in b and b["gru_kp"].notna().any():
        ok = b["gru_kp"].notna()
        fig.add_scatter(x=mid[ok], y=b.loc[ok, "gru_kp"], mode="lines+markers", name="GRU ensemble, 80% interval",
                        line=dict(color=GRU, width=2.2), marker=dict(size=7, color=GRU, line=dict(color="white", width=1)),
                        error_y=dict(type="data", symmetric=False, color=GRU, thickness=1.3, width=3,
                                     array=(b.loc[ok, "gru_interval_hi"] - b.loc[ok, "gru_kp"]).clip(lower=0),
                                     arrayminus=(b.loc[ok, "gru_kp"] - b.loc[ok, "gru_interval_lo"]).clip(lower=0)),
                        customdata=np.column_stack([b.loc[ok, "gru_interval_lo"], b.loc[ok, "gru_interval_hi"]]),
                        hovertemplate="GRU %{y:.2f} (80%: %{customdata[0]:.2f}–%{customdata[1]:.2f})<extra></extra>")
        warned = ok & b.get("gru_warning", pd.Series(False, index=b.index)).fillna(False).astype(bool)
        if warned.any():
            fig.add_scatter(x=mid[warned], y=[9.35] * int(warned.sum()), mode="markers", name="storm warning",
                            marker=dict(symbol="triangle-down", size=11, color=WARNING),
                            hovertemplate="storm warning<extra></extra>")
    _storm_line(fig)
    if selected is not None:
        fig.add_vrect(x0=selected, x1=selected + BLOCK, fillcolor="rgba(37,125,224,.10)", line_width=0)
    if now is not None:
        fig.add_vline(x=now, line=dict(color=MUTED, width=1, dash="dot"),
                      annotation=dict(text="now", font=dict(size=11, color=MUTED), yanchor="top", y=1))
    fig.update_layout(title=title, height=height, bargap=0, barmode="overlay",
                      yaxis=dict(title="Kp", range=[0, 9.7], tickvals=list(range(10))),
                      xaxis=dict(title="time (UTC)"), hovermode="x unified")
    return fig


SW_PANELS = {
    "field": ("Interplanetary magnetic field (GSM)", "nT"),
    "speed": ("Solar wind speed", "km/s"),
    "density": ("Proton density", "cm⁻³"),
    "newell": ("Newell coupling function", "(km/s)^4/3 nT^2/3"),
}


def solar_wind_figures(sw, shade=(), now=None, time_label="UTC, at Earth's bow shock", height=240):
    """Four separate figures: Bz and By, speed, density, Newell coupling.

    sw: DataFrame with time_utc and bz_gsm, by_gsm, speed, density (newell optional, computed if absent).
    shade: (start, end) spans to highlight, e.g. the model's 180-minute window.
    """
    sw = sw.sort_values("time_utc")
    t = sw["time_utc"]
    if "newell" not in sw:
        from .model import newell_coupling
        sw = sw.assign(newell=newell_coupling(sw["bz_gsm"], sw["speed"], sw["by_gsm"]))
    figs = {}
    for key, (title, unit) in SW_PANELS.items():
        fig = go.Figure()
        if key == "field":
            south = sw["bz_gsm"].where(sw["bz_gsm"] < 0, 0).where(sw["bz_gsm"].notna())
            fig.add_scatter(x=t, y=south, mode="lines", line=dict(width=0), fill="tozeroy",
                            fillcolor="rgba(198,40,40,.22)", name="southward Bz (drives storms)", hoverinfo="skip")
            fig.add_scatter(x=t, y=sw["by_gsm"], mode="lines", line=dict(color=LGBM, width=1.8), name="By",
                            hovertemplate="By %{y:.1f} nT<extra></extra>")
            fig.add_scatter(x=t, y=sw["bz_gsm"], mode="lines", line=dict(color=INK, width=2.4), name="Bz",
                            hovertemplate="Bz %{y:.1f} nT<extra></extra>")
            fig.add_hline(y=0, line=dict(color="#8a8f9c", width=1))
        else:
            colour = {"speed": "#00876c", "density": theme.GRU, "newell": "#c2410c"}[key]
            fig.add_scatter(x=t, y=sw[key], mode="lines", line=dict(color=colour, width=2.4), name=title,
                            hovertemplate=f"%{{y:,.1f}} {unit}<extra></extra>")
        for start, end in shade:
            fig.add_vrect(x0=start, x1=end, fillcolor=WINDOW_FILL, line_width=0, layer="below")
        if now is not None:
            fig.add_vline(x=now, line=dict(color=MUTED, width=1, dash="dot"))
        yaxis = dict(title=unit, type="log" if key == "newell" else "linear")
        if key == "newell" and sw["newell"].notna().any():
            top = float(np.log10(max(sw["newell"].max(), 10.0)))
            yaxis["range"] = [0, top + 0.3]          # below 1 the coupling is negligible (northward field)
        fig.update_layout(title=dict(text=f"<b>{title}</b> <span style='font-size:13px;color:{MUTED}'>({time_label})</span>",
                                     font=dict(size=16)), height=height + (60 if key == "field" else 30),
                          margin=dict(l=76, r=24, t=50, b=110 if key == "field" else 64), showlegend=(key == "field"),
                          legend=dict(orientation="h", yanchor="top", y=-0.34, xanchor="left", x=0),
                          yaxis=yaxis, xaxis=dict(title=None), hovermode="x unified")
        figs[key] = fig
    return figs


def window_frame(raw, end_minute):
    """A (1, 180, 5) window as a DataFrame on its minute times (end_minute = last minute)."""
    from .model import RAW_CHANNELS, WINDOW
    times = pd.date_range(end=pd.Timestamp(end_minute), periods=WINDOW, freq="min")
    frame = pd.DataFrame(np.asarray(raw)[0], columns=list(RAW_CHANNELS))
    frame.insert(0, "time_utc", times)
    return frame


def sensitivity_map(bz_values, speed_values, kp, current=None, warning_kp=None):
    """Forecast Kp over a grid of the new regime's Bz and speed (light = low, dark = high)."""
    fig = go.Figure(go.Heatmap(x=speed_values, y=bz_values, z=kp, zmin=0, zmax=9, colorscale=theme.KP_SCALE,
                               colorbar=dict(title=dict(text="forecast Kp", side="right"), tickvals=list(range(10))),
                               hovertemplate="speed %{x:.0f} km/s<br>Bz %{y:.0f} nT<br>Kp %{z:.2f}<extra></extra>"))
    fig.add_contour(x=speed_values, y=bz_values, z=kp, showscale=False, contours=dict(
        start=STORM_KP, end=STORM_KP, size=1, coloring="none", showlabels=False),
        line=dict(color=INK, width=2, dash="dash"), name="storm level",
        hoverinfo="skip")
    if current is not None:
        fig.add_scatter(x=[current[0]], y=[current[1]], mode="markers", name="your scenario",
                        marker=dict(symbol="x-thin", size=16, color="white", line=dict(width=3, color="white")))
    fig.update_layout(title="Forecast Kp for every speed and Bz of the new regime", height=430,
                      xaxis=dict(title="solar wind speed of the new regime (km/s)", showgrid=False),
                      yaxis=dict(title="Bz of the new regime (nT, GSM)", showgrid=False), showlegend=False)
    return fig


def ranking(scores, metric="RMSE of Kp, all forecasts", highlight=("GRU, seed ensemble", "LightGBM")):
    """Forecasts ordered by a score with 95% bootstrap intervals (lower is better)."""
    d = scores[scores["metric"] == metric].sort_values("value", ascending=False).reset_index(drop=True)
    colours = [GRU if f == highlight[0] else LGBM if f == highlight[1] else INK for f in d["forecast"]]
    sizes = [16 if f in highlight else 12 for f in d["forecast"]]
    best = d["value"].min()
    fig = go.Figure()
    fig.add_vrect(x0=d.loc[d["value"].idxmin(), "ci95_low"], x1=d.loc[d["value"].idxmin(), "ci95_high"],
                  fillcolor="rgba(37,125,224,.10)", line_width=0, layer="below")
    fig.add_vline(x=best, line=dict(color=GRU, width=1.4, dash="dot"))
    fig.add_scatter(
        x=d["value"], y=d["forecast"], mode="markers",
        marker=dict(size=sizes, color=colours, line=dict(color="white", width=1.5)),
        error_x=dict(type="data", symmetric=False, array=d["ci95_high"] - d["value"],
                     arrayminus=d["value"] - d["ci95_low"], color="#4a4f5c", thickness=2.4, width=6),
        customdata=d[["ci95_low", "ci95_high"]].to_numpy(),
        hovertemplate="<b>%{y}</b><br>%{x:.3f} (95%: %{customdata[0]:.3f}–%{customdata[1]:.3f})<extra></extra>")
    fig.add_scatter(x=d["ci95_high"], y=d["forecast"], mode="text", text=[f"  {v:.3f}" for v in d["value"]],
                    textposition="middle right", textfont=dict(size=13, color=INK), hoverinfo="skip")
    fig.update_layout(title=f"<b>{metric}</b>, test 2021–2025 (lower is better), 95% bootstrap intervals",
                      height=90 + 40 * len(d), showlegend=False,
                      xaxis=dict(title=metric.split(",")[0], range=[d["ci95_low"].min() * 0.97, d["ci95_high"].max() * 1.08]),
                      yaxis=dict(title=None, showgrid=False, tickfont=dict(size=14, color=INK)),
                      margin=dict(l=20, r=30, t=56, b=60))
    return fig
