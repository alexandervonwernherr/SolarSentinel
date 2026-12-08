"""Track record at this level: how the GRU seed ensemble did in the past when it forecast about the same Kp.

Past forecasts: the test period 2021-2025 and the holdout year 2026 of the final comparison (17,015
forecasts, none of them seen in training). Forecasts "at this level" are those within 0.5 Kp of the
current forecast; if fewer than 40 lie so close, the 40 nearest are used, and the range is stated.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from . import theme

HALF_WIDTH = 0.5
MIN_CASES = 40
OUTCOMES = [("quiet (below 3−)", -1.0, 2.5), ("unsettled (3− to 3+)", 2.5, 3.5), ("active (4− to 4+)", 3.5, 4.5),
            ("G1 (5− to 5+)", 4.5, 5.5), ("G2 (6− to 6+)", 5.5, 6.5), ("G3 (7− to 7+)", 6.5, 7.5),
            ("G4 (8− to 8+)", 7.5, 8.5), ("G5 (9−, 9o)", 8.5, 9.5)]
PREFIX = "gru_ensemble__"


def past_forecasts(evaluation):
    """The past forecasts of the GRU seed ensemble with the observed Kp (one row per target block)."""
    return pd.DataFrame({"target_block_utc": evaluation["target_block_utc"], "period": evaluation["period"],
                         "kp": evaluation[PREFIX + "kp"].astype(float), "lo": evaluation[PREFIX + "interval_lo"],
                         "hi": evaluation[PREFIX + "interval_hi"], "warning": evaluation[PREFIX + "warning"].astype(bool),
                         "observed": evaluation["observed_kp"].astype(float), "storm": evaluation["storm"].astype(bool)})


def similar(past, kp):
    """Past forecasts at this level: within 0.5 Kp, or the 40 nearest if fewer lie so close."""
    distance = (past["kp"] - kp).abs()
    width = max(HALF_WIDTH, float(np.sort(distance.to_numpy())[MIN_CASES - 1]))
    return past[distance <= width + 1e-12], width


def record(past, kp):
    """Numbers of the track record at the level of a forecast Kp."""
    cases, width = similar(past, kp)
    error = cases["kp"] - cases["observed"]
    inside = (cases["observed"] >= cases["lo"] - 1e-9) & (cases["observed"] <= cases["hi"] + 1e-9)
    shares = {name: float(((cases["observed"] > low) & (cases["observed"] <= high)).mean())
              for name, low, high in OUTCOMES}
    warned = cases[cases["warning"]]
    return {"kp": float(kp), "cases": int(len(cases)), "range": (float(cases["kp"].min()), float(cases["kp"].max())),
            "half_width": width, "observed_median": float(cases["observed"].median()),
            "observed_q10": float(cases["observed"].quantile(0.1)), "observed_q90": float(cases["observed"].quantile(0.9)),
            "mean_error": float(error.mean()), "rmse": float(np.sqrt(np.mean(error ** 2))),
            "within_one": float((error.abs() <= 1.0 + 1e-9).mean()), "coverage": float(inside.mean()),
            "storm_share": float(cases["storm"].mean()), "warnings": int(len(warned)),
            "warning_hits": float(warned["storm"].mean()) if len(warned) else float("nan"), "outcomes": shares}


def outcome_figure(rec, title=None):
    """What was observed after past forecasts at this level: share of each outcome class."""
    names = [name for name, _, _ in OUTCOMES]
    values = [100 * rec["outcomes"][n] for n in names]
    middles = [min(max((low + high) / 2, 0.5), 9.0) for _, low, high in OUTCOMES]
    figure = go.Figure(go.Bar(
        x=values, y=names, orientation="h", marker=dict(color=[theme.kp_colour(m) for m in middles],
                                                         line=dict(color=theme.INK, width=1)),
        text=[f"{v:.0f}%" if v >= 0.5 else ("<1%" if v > 0 else "") for v in values], textposition="outside",
        textfont=dict(size=13, color=theme.INK), cliponaxis=False,
        hovertemplate="%{y}: %{x:.1f}% of the past cases<extra></extra>"))
    low, high = rec["range"]
    figure.update_layout(
        title=title or (f"<b>Track record at this level</b>: what was observed after {rec['cases']:,} past forecasts of "
                        f"Kp {low:.1f} to {high:.1f}"),
        width=1000, height=470, showlegend=False, margin=dict(l=20, r=60, t=70, b=110),
        xaxis=dict(title="share of the past cases (%)", range=[0, max(values) * 1.18 + 2]),
        yaxis=dict(autorange="reversed", showgrid=False))
    figure.add_annotation(text="Past forecasts of the GRU seed ensemble in 2021–2026 that were not seen in training. "
                               "Bar colour: Kp scale (light = quiet, dark = extreme storm).",
                          xref="paper", yref="paper", x=0, xanchor="left", y=0, yanchor="top", yshift=-60,
                          showarrow=False, align="left", font=dict(size=12, color=theme.MUTED))
    return figure


def level_figure(past, kp, title=None):
    """Observed Kp after past forecasts, by forecast level (boxes); the level of the current forecast in colour."""
    edges = np.arange(0, 10)
    level = np.clip(np.floor(past["kp"]), 0, 8).astype(int)
    current = int(min(max(np.floor(kp), 0), 8))
    figure = go.Figure()
    for k in edges[:-1]:
        part = past.loc[level == k, "observed"]
        if part.empty:
            continue
        this = k == current
        figure.add_trace(go.Box(
            y=part, x=[f"{k} to {k + 1}"] * len(part), name=f"{k} to {k + 1}", boxpoints=False, width=0.62,
            fillcolor=theme.kp_colour(k + 0.5) if this else "#e4e6eb",
            line=dict(color=theme.INK if this else "#7d828f", width=2 if this else 1.3),
            hovertemplate=f"forecast {k} to {k + 1} ({len(part)} cases)<br>observed Kp %{{y:.2f}}<extra></extra>"))
        figure.add_annotation(x=f"{k} to {k + 1}", y=9.35, yanchor="bottom", showarrow=False, text=f"n = {len(part):,}",
                              font=dict(size=12, color=theme.INK if this else theme.MUTED))
    figure.add_trace(go.Scatter(x=[f"{current} to {current + 1}"], y=[kp], mode="markers",
                                marker=dict(symbol="diamond", size=14, color=theme.GRU, line=dict(color="white", width=1.5)),
                                name=f"current forecast Kp {kp:.2f}", hovertemplate="current forecast %{y:.2f}<extra></extra>"))
    figure.add_hline(y=14 / 3, line=dict(color=theme.WARNING, width=1.5, dash="dot"))
    figure.add_annotation(x=0, xref="paper", xanchor="left", y=14 / 3, yanchor="bottom", showarrow=False,
                          text="storm level (Kp 5−)", font=dict(color=theme.WARNING, size=12))
    figure.update_layout(
        title=title or "<b>Observed Kp after past forecasts</b>, by forecast level (2021–2026)",
        width=1000, height=540, showlegend=True, margin=dict(l=20, r=30, t=80, b=140),
        xaxis=dict(title="forecast Kp of the GRU seed ensemble", showgrid=False),
        yaxis=dict(title="observed Kp", range=[0, 9.9], dtick=1),
        legend=dict(orientation="h", x=0, xanchor="left", y=-0.17, yanchor="top"))
    figure.add_annotation(text="Box: middle half of the observed Kp; line: median; whiskers: lowest and highest observed "
                               "Kp. Coloured box: the level of the current forecast.",
                          xref="paper", yref="paper", x=0, xanchor="left", y=0, yanchor="top", yshift=-104,
                          showarrow=False, align="left", font=dict(size=12, color=theme.MUTED))
    for trace in figure.data[:-1]:
        trace.showlegend = False
    return figure
