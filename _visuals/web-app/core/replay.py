"""Storm replay with a play button: the storm block by block, as the forecasts were issued.

Each frame is one issue time. The forecast for the coming block was made from the solar wind
measured before that time (about 1 h before the block starts); the observed Kp of a block is shown
only once the block is over. The solar wind figure shows the same issue times, with the 3-hour
input window of the forecast shaded.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from . import theme

STORM_LINE = 14 / 3
QUANTITIES = {"bz_gsm": ("Bz (north-south field)", "nT", "#2166ac"), "speed": ("speed", "km/s", "#00876c"),
              "density": ("density", "cm⁻³", "#7b3294"), "newell": ("Newell coupling", "", "#c2410c")}
FRAME_MS = 650


def _controls(labels, menu_y):
    """Play and pause buttons and a slider over the issue times."""
    buttons = [dict(label="▶ Play", method="animate",
                    args=[None, dict(frame=dict(duration=FRAME_MS, redraw=True), fromcurrent=True,
                                     transition=dict(duration=0))]),
               dict(label="❚❚ Pause", method="animate",
                    args=[[None], dict(frame=dict(duration=0, redraw=False), mode="immediate")])]
    steps = [dict(method="animate", label=label,
                  args=[[label], dict(frame=dict(duration=0, redraw=True), mode="immediate")]) for label in labels]
    menus = [dict(type="buttons", direction="left", x=0, xanchor="left", y=menu_y, yanchor="top", showactive=False,
                  pad=dict(r=8, t=0), buttons=buttons, font=dict(size=13, color=theme.INK), bgcolor="#f3f4f7",
                  bordercolor="#8a8f9c")]
    # the issue time sits at the slider's right end, so the buttons on the left never cover it in a narrow card
    slider = [dict(active=0, x=0.22, len=0.78, xanchor="left", y=menu_y + 0.02, yanchor="top", pad=dict(t=0, b=0),
                   currentvalue=dict(prefix="issued ", suffix=" UTC", xanchor="right",
                                     font=dict(size=13, color=theme.INK)),
                   tickcolor="#8a8f9c", font=dict(size=11, color=theme.MUTED), steps=steps)]
    return menus, slider


def kp_animation(blocks, title=None):
    """Animated Kp timeline of a storm window.

    blocks: one row per target block with issue_utc, target_block_utc, observed_kp, gru_kp,
    gru_interval_lo, gru_interval_hi, gru_warning (as in the replay data).
    """
    b = blocks.sort_values("target_block_utc").reset_index(drop=True)
    mid = b["target_block_utc"] + pd.Timedelta(minutes=90)
    start, end = b["target_block_utc"].min(), b["target_block_utc"].max() + pd.Timedelta(hours=3)
    labels = [f"{t:%d %b %H:%M}" for t in b["issue_utc"]]

    def traces(k):
        issued = b.index <= k
        known = (b["target_block_utc"] + pd.Timedelta(hours=3)) <= b["issue_utc"].iloc[k]
        observed = go.Bar(x=mid, y=np.where(known, b["observed_kp"], np.nan), width=3 * 3600e3 * 0.86,
                          marker=dict(color=[theme.kp_colour(v) for v in b["observed_kp"]],
                                      line=dict(color="#5f6573", width=1)),
                          name="observed Kp (shown once the block is over)",
                          hovertemplate="%{x|%d %b %H:%M} UTC: observed Kp %{y:.2f}<extra></extra>")
        past = go.Scatter(x=mid[issued], y=b["gru_kp"][issued], mode="lines+markers",
                          line=dict(color=theme.GRU, width=2.2), marker=dict(size=7, color=theme.GRU),
                          error_y=dict(type="data", symmetric=False, array=(b["gru_interval_hi"] - b["gru_kp"])[issued],
                                       arrayminus=(b["gru_kp"] - b["gru_interval_lo"])[issued], color=theme.GRU,
                                       thickness=1.4, width=3),
                          name="our forecasts with 80% interval",
                          hovertemplate="%{x|%d %b %H:%M} UTC: forecast Kp %{y:.2f}<extra></extra>")
        warned = b["gru_warning"].iloc[k]
        current = go.Scatter(x=[mid.iloc[k]], y=[b["gru_kp"].iloc[k]], mode="markers",
                             marker=dict(size=17, symbol="diamond", color=theme.WARNING if warned else theme.GRU,
                                         line=dict(color="white", width=2)),
                             name="forecast just issued (red: storm warning)",
                             hovertemplate="just issued: Kp %{y:.2f}<extra></extra>")
        return [observed, past, current]

    def layout(k):
        row = b.iloc[k]
        g, words = theme.g_class(row["gru_kp"])
        text = (f"<b>issued {row['issue_utc']:%d %b %H:%M} UTC</b> for {row['target_block_utc']:%H:%M}–"
                f"{row['target_block_utc'] + pd.Timedelta(hours=3):%H:%M} UTC: Kp {row['gru_kp']:.2f} "
                f"({g + ', ' if g else ''}{words}), interval {row['gru_interval_lo']:.1f}–{row['gru_interval_hi']:.1f}"
                + ("; <span style='color:#c62828'><b>storm warning</b></span>" if row["gru_warning"] else ""))
        return dict(shapes=[dict(type="line", x0=row["issue_utc"], x1=row["issue_utc"], y0=0, y1=1, yref="paper",
                                 line=dict(color=theme.INK, width=1.8, dash="dash")),
                            dict(type="line", x0=start, x1=end, y0=STORM_LINE, y1=STORM_LINE,
                                 line=dict(color=theme.WARNING, width=1.4, dash="dot"))],
                    annotations=[dict(x=0, xref="paper", y=1.02, yref="paper", xanchor="left", yanchor="bottom",
                                      showarrow=False, align="left", text=text, font=dict(size=13, color=theme.INK)),
                                 dict(x=1, xref="paper", xanchor="right", y=STORM_LINE, yanchor="bottom",
                                      showarrow=False, text="storm level (Kp 5−)",
                                      font=dict(color=theme.WARNING, size=12))])

    figure = go.Figure(data=traces(0), frames=[go.Frame(name=labels[k], data=traces(k), layout=layout(k))
                                               for k in range(len(b))])
    menus, slider = _controls(labels, -0.3)
    figure.update_layout(
        **layout(0), title=dict(text=title or "<b>Storm replay</b>: Kp block by block", y=0.98, yanchor="top"),
        width=1150, height=640, barmode="overlay", margin=dict(l=20, r=30, t=100, b=230),
        xaxis=dict(range=[start, end], title="UTC (dashed line: time the forecast was issued)",
                   tickformat="%d %b<br>%H:%M", dtick=6 * 3600e3),
        yaxis=dict(title="Kp", range=[0, 9.4], dtick=1),
        legend=dict(orientation="h", x=0, xanchor="left", y=-0.6, yanchor="top"),
        updatemenus=menus, sliders=slider)
    return figure


def solar_wind_animation(solar_wind, blocks, quantity="bz_gsm", title=None):
    """Animated solar wind at the bow shock (5-minute values) for the same issue times as kp_animation:
    measured up to the issue time, the 3-hour input window of that forecast shaded."""
    name, unit, colour = QUANTITIES[quantity]
    b = blocks.sort_values("target_block_utc").reset_index(drop=True)
    start, end = b["target_block_utc"].min() - pd.Timedelta(hours=3), b["target_block_utc"].max() + pd.Timedelta(hours=3)
    sw = solar_wind[(solar_wind["time_utc"] >= start) & (solar_wind["time_utc"] <= end)].sort_values("time_utc")
    values = sw[quantity].to_numpy(dtype=float)
    finite = values[np.isfinite(values)]
    low, high = (float(finite.min()), float(finite.max())) if len(finite) else (0.0, 1.0)
    pad = 0.08 * max(high - low, 1.0)
    labels = [f"{t:%d %b %H:%M}" for t in b["issue_utc"]]

    def traces(k):
        issue = b["issue_utc"].iloc[k]
        seen = (sw["time_utc"] <= issue).to_numpy()
        return [go.Scatter(x=sw["time_utc"], y=np.where(seen, values, np.nan), mode="lines",
                           line=dict(color=colour, width=2.2), name=f"{name} measured before the issue time",
                           connectgaps=False, hovertemplate="%{x|%d %b %H:%M} UTC: %{y:.1f}<extra></extra>")]

    def layout(k):
        issue = b["issue_utc"].iloc[k]
        shapes = [dict(type="rect", x0=issue - pd.Timedelta(hours=3), x1=issue, y0=0, y1=1, yref="paper",
                       fillcolor="rgba(37, 125, 224, 0.12)", line_width=0, layer="below"),
                  dict(type="line", x0=issue, x1=issue, y0=0, y1=1, yref="paper",
                       line=dict(color=theme.INK, width=1.8, dash="dash"))]
        if quantity == "bz_gsm":
            shapes.append(dict(type="line", x0=start, x1=end, y0=0, y1=0, line=dict(color="#8a8f9c", width=1)))
        return dict(shapes=shapes)

    figure = go.Figure(data=traces(0), frames=[go.Frame(name=labels[k], data=traces(k), layout=layout(k))
                                               for k in range(len(b))])
    menus, slider = _controls(labels, -0.46)
    figure.update_layout(
        **layout(0),
        title=dict(text=title or f"<b>Solar wind at the bow shock</b>: {name} (5-minute values)", y=0.98, yanchor="top"),
        width=1150, height=540, margin=dict(l=20, r=30, t=70, b=250), showlegend=True,
        xaxis=dict(range=[start, end], title="UTC (blue band: the 3 hours the forecast was made from)",
                   tickformat="%d %b<br>%H:%M", dtick=6 * 3600e3),
        yaxis=dict(title=f"{name} ({unit})" if unit else name, range=[low - pad, high + pad]),
        legend=dict(orientation="h", x=0, xanchor="left", y=-0.8, yanchor="top"),
        updatemenus=menus, sliders=slider)
    return figure
