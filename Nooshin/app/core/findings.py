"""Figures of the key findings of the final comparison, built from its tables and the evaluation data.

Every figure is interactive. Colours: GRU seed ensemble blue, LightGBM orange, the official NOAA SWPC
forecast dark red, persistence grey; magnitudes on one hue from light (low) to dark (high).
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from . import theme
from .theme import GRID, GRU, INK, LGBM, MUTED

SWPC = "#9b1c31"
PERSIST = "#6b7080"
HP30 = "#00a886"
COLOURS = {"GRU, seed ensemble": GRU, "LightGBM": LGBM, "NOAA SWPC 3-day forecast": SWPC, "Persistence": PERSIST}
STATES = ["warned at onset", "warned later in the event", "never warned"]


def _rgba(hex_colour, alpha):
    h = hex_colour.lstrip("#")
    return f"rgba({int(h[0:2], 16)},{int(h[2:4], 16)},{int(h[4:6], 16)},{alpha})"


# ---------------------------------------------------------------------------
# Kp warning against Hp30 warning: where the 293 storm events go.
# ---------------------------------------------------------------------------
def hp30_sankey(hp30_events):
    kp_fb, hp_fb = hp30_events["kp_first_warning_block"], hp30_events["hp30_first_warning_block"]

    def state(fb):
        return np.where(fb == 0, 0, np.where(fb > 0, 1, 2))

    s_kp, s_hp = state(kp_fb), state(hp_fb)
    earlier_hp = (hp_fb >= 0) & ((kp_fb < 0) | (hp_fb < kp_fb))
    earlier_kp = (kp_fb >= 0) & ((hp_fb < 0) | (kp_fb < hp_fb))
    kind = np.where(earlier_hp, 0, np.where(earlier_kp, 1, 2))
    n = len(hp30_events)
    kinds = [("first warning earlier with Hp30", _rgba(HP30, 0.78)), ("first warning earlier with Kp", _rgba(GRU, 0.78)),
             ("same block, or both never", "rgba(150,155,166,0.38)")]
    source, target, value, colour, label = [], [], [], [], []
    for kl in range(3):
        for kr in range(3):
            for k in (2, 0, 1):
                count = int(((s_kp == kl) & (s_hp == kr) & (kind == k)).sum())
                if count:
                    source.append(kl), target.append(3 + kr), value.append(count), colour.append(kinds[k][1])
                    label.append(kinds[k][0])
    nodes = [f"{STATES[k]}<br><b>{int((s_kp == k).sum())}</b> events ({(s_kp == k).mean():.0%})" for k in range(3)] + \
            [f"{STATES[k]}<br><b>{int((s_hp == k).sum())}</b> events ({(s_hp == k).mean():.0%})" for k in range(3)]
    ys = [0.17, 0.52, 0.85]
    fig = go.Figure(go.Sankey(
        arrangement="fixed",
        node=dict(label=nodes, color=["#2b2f3a"] * 6, pad=26, thickness=22, line=dict(width=0),
                  x=[0.001] * 3 + [0.999] * 3, y=ys + ys,
                  hovertemplate="%{label}<extra></extra>"),
        link=dict(source=source, target=target, value=value, color=colour, customdata=label,
                  hovertemplate="%{source.label} → %{target.label}<br>%{value} events: %{customdata}<extra></extra>"),
        textfont=dict(size=14, color=INK)))
    for x, text, colour_text, anchor in [(0.0, "<b>Kp warning</b><br>GRU seed ensemble", GRU, "left"),
                                         (1.0, "<b>Hp30 warning</b><br>multi-task GRU", "#00876c", "right")]:
        fig.add_annotation(x=x, y=1.12, xref="paper", yref="paper", text=text, showarrow=False, xanchor=anchor,
                           font=dict(size=15, color=colour_text), align=anchor)
    legend = "   ".join(f"<span style='color:{c.replace('0.78', '1').replace('0.38', '0.9')}'>■</span> "
                        f"{name}: <b>{int((kind == k).sum())}</b> events" for k, (name, c) in enumerate(kinds))
    fig.add_annotation(x=0.5, y=-0.1, xref="paper", yref="paper", text=legend, showarrow=False,
                       font=dict(size=14, color=INK))
    fig.update_layout(title=dict(text=f"<b>Where the {n} storm events go</b> when the Kp warning is replaced by the "
                                      "Hp30 warning (same warning budget, test 2021–2025)", x=0.01),
                      width=1150, height=640, margin=dict(l=20, r=20, t=130, b=80), font=dict(size=14))
    return fig


# ---------------------------------------------------------------------------
# Cost of the operational input: bootstrap distribution of each score change in 3-D.
# ---------------------------------------------------------------------------
METRIC_ORDER = ["RMSE", "RMSE, storm targets", "HSS", "POD", "FAR", "onset POD"]


def _kde(samples, grid):
    """Gaussian kernel density with Scott's bandwidth (as scipy.stats.gaussian_kde)."""
    samples = np.asarray(samples, dtype=np.float64)
    bandwidth = samples.std(ddof=1) * len(samples) ** (-1 / 5)
    z = (grid[:, None] - samples[None, :]) / bandwidth
    return np.exp(-0.5 * z ** 2).sum(axis=1) / (len(samples) * bandwidth * np.sqrt(2 * np.pi))


def nowcast_cost_3d(bootstrap, changes):
    """One density curtain per score and forecast, standing one behind the other; the floor bar is the 95% interval."""
    grid = np.linspace(-0.045, 0.045, 300)
    colour = {"Persistence": PERSIST, "LightGBM": LGBM}
    fig = go.Figure()
    for r, metric in enumerate(METRIC_ORDER):
        for j, model in enumerate(["LightGBM", "Persistence"]):
            depth = 2.2 * r + 0.9 * j
            dens = _kde(bootstrap[f"{model} | {metric}"], grid)
            dens = dens / dens.max()
            keep = dens > 0.01
            gx, gz = grid[keep][::2], dens[keep][::2]
            row = changes.loc[(model, metric)]
            c = colour[model]
            fig.add_surface(x=np.vstack([gx, gx]), y=np.full((2, len(gx)), depth), z=np.vstack([gz, np.zeros(len(gx))]),
                            surfacecolor=np.zeros((2, len(gx))), colorscale=[[0, c], [1, c]], cmin=0, cmax=1,
                            showscale=False, opacity=0.42, hoverinfo="skip",
                            lighting=dict(ambient=1.0, diffuse=0.0, specular=0.0, fresnel=0.0))
            fig.add_scatter3d(x=gx, y=np.full(len(gx), depth), z=gz, mode="lines", line=dict(color=c, width=5),
                              showlegend=False, hovertemplate=f"<b>{model}</b>, {metric}<br>change %{{x:+.4f}}<extra></extra>")
            fig.add_scatter3d(x=[row["95% low"], row["95% high"]], y=[depth, depth], z=[0, 0], mode="lines",
                              line=dict(color=c, width=10), showlegend=False,
                              hovertemplate=(f"<b>{model}</b>, {metric}<br>95% interval [{row['95% low']:+.4f}, "
                                             f"{row['95% high']:+.4f}]<extra></extra>"))
            fig.add_scatter3d(x=[row["change"]], y=[depth], z=[0], mode="markers", showlegend=False,
                              marker=dict(size=5, color="white", line=dict(color=c, width=3)),
                              hovertemplate=f"<b>{model}</b>, {metric}<br>change {row['change']:+.4f}<extra></extra>")
    last = 2.2 * (len(METRIC_ORDER) - 1) + 0.9
    fig.add_scatter3d(x=[0, 0], y=[-0.6, last + 0.6], z=[0, 0], mode="lines", line=dict(color=INK, width=4),
                      showlegend=False, hoverinfo="skip")
    for model, c in colour.items():
        fig.add_scatter3d(x=[None], y=[None], z=[None], mode="lines", line=dict(color=c, width=8), name=model)
    fig.update_layout(
        title=dict(text="<b>Cost of the operational input</b>: bootstrap distribution of each score change "
                        "(GFZ nowcast − definitive Kp as input)", x=0.01),
        scene=dict(xaxis=dict(title="change of the score", range=[grid[0], grid[-1]], backgroundcolor="white",
                              gridcolor="#e3e6ec", tickvals=[-0.04, -0.02, 0, 0.02, 0.04],
                              ticktext=["−0.04", "−0.02", "0", "+0.02", "+0.04"], tickfont=dict(size=12, color=INK)),
                   yaxis=dict(title="", tickvals=[2.2 * r + 0.45 for r in range(len(METRIC_ORDER))],
                              ticktext=METRIC_ORDER, backgroundcolor="white", gridcolor="#e3e6ec",
                              tickfont=dict(size=13, color=INK)),
                   zaxis=dict(title="", showticklabels=False, backgroundcolor="white", showgrid=False, range=[0, 1.05]),
                   aspectmode="manual", aspectratio=dict(x=1.3, y=1.6, z=0.5),
                   camera=dict(eye=dict(x=0.98, y=-1.68, z=0.66), center=dict(x=0, y=0, z=-0.08)),
                   domain=dict(x=[0, 1], y=[0.04, 1])),
        width=1150, height=760, margin=dict(l=0, r=0, t=70, b=40), legend=dict(x=0.02, y=0.95, font=dict(size=14)))
    fig.add_annotation(x=0.01, y=0.0, xref="paper", yref="paper", showarrow=False, xanchor="left",
                       text="curtain: density of 2,000 paired block-bootstrap resamples; bar on the floor: 95% interval; "
                            "white dot: observed change. Drag to rotate, scroll to zoom.",
                       font=dict(size=13, color=MUTED))
    return fig


# ---------------------------------------------------------------------------
# Official NOAA SWPC forecast by its lead time.
# ---------------------------------------------------------------------------
def swpc_by_lead(table, metric):
    d = table[table["metric"] == metric]
    fig = go.Figure()
    for name in ["NOAA SWPC 3-day forecast", "Persistence", "LightGBM", "GRU, seed ensemble"]:
        part = d[d["forecast"] == name].sort_values("lead_h")
        c = COLOURS[name]
        fig.add_scatter(x=np.r_[part["lead_h"], part["lead_h"][::-1]], y=np.r_[part["high"], part["low"][::-1]],
                        mode="lines", fill="toself", fillcolor=_rgba(c, 0.14), line=dict(width=0), hoverinfo="skip",
                        showlegend=False)
        fig.add_scatter(x=part["lead_h"], y=part["value"], mode="lines+markers", name=name,
                        line=dict(color=c, width=3, dash="dot" if name == "Persistence" else "solid"),
                        marker=dict(size=10, color=c, line=dict(color="white", width=1.5)),
                        customdata=part[["low", "high", "n"]].to_numpy(),
                        hovertemplate=(f"<b>{name}</b><br>SWPC lead %{{x}} h<br>{metric} %{{y:.3f}} "
                                       "(95%: %{customdata[0]:.3f}–%{customdata[1]:.3f})<br>%{customdata[2]} blocks"
                                       "<extra></extra>"))
    better = "lower" if metric == "RMSE" else "higher"
    fig.update_layout(title=f"<b>{metric} against the lead time of the official NOAA SWPC forecast</b> "
                            f"(2022–2025, {better} is better)", height=480,
                      xaxis=dict(title="lead time of the SWPC forecast (h); ours is always about 1 h",
                                 tickvals=sorted(d["lead_h"].unique())),
                      yaxis=dict(title=metric), legend=dict(orientation="h", y=-0.22, x=0))
    return fig


# ---------------------------------------------------------------------------
# The four pre-registered hypotheses.
# ---------------------------------------------------------------------------
def hypotheses(table):
    """One row per pre-registered hypothesis, each with its own symmetric axis around zero, so that small and
    large differences are equally readable."""
    from plotly.subplots import make_subplots
    n = len(table)
    titles = [f"<b>{r.hypothesis}</b>: {r.forecast} − {r.reference} · {r.metric} ({r['better is']} is better)"
              for _, r in table.iterrows()]
    fig = make_subplots(rows=n, cols=1, subplot_titles=titles, vertical_spacing=0.14)
    for i, (_, r) in enumerate(table.iterrows(), start=1):
        better = (r["difference"] < 0) == (r["better is"] == "lower")
        colour = ("#00876c" if better else SWPC) if r["ci_excludes_zero"] else PERSIST
        span = max(abs(r["ci95_low"]), abs(r["ci95_high"])) * 1.35
        fig.add_vrect(x0=-span if r["better is"] == "lower" else 0, x1=0 if r["better is"] == "lower" else span,
                      fillcolor="rgba(0,135,108,.07)", line_width=0, row=i, col=1)
        fig.add_vline(x=0, line=dict(color=INK, width=1.6), row=i, col=1)
        fig.add_scatter(x=[r["difference"]], y=[0], mode="markers", marker=dict(size=16, color=colour,
                        line=dict(color="white", width=1.5)),
                        error_x=dict(type="data", symmetric=False, array=[r["ci95_high"] - r["difference"]],
                                     arrayminus=[r["difference"] - r["ci95_low"]], color=colour, thickness=3, width=10),
                        hovertemplate=(f"<b>{r.hypothesis}</b><br>difference {r['difference']:+.4f}<br>95% interval "
                                       f"{r['ci95_low']:+.4f} to {r['ci95_high']:+.4f}<br>{r['result']}<extra></extra>"),
                        row=i, col=1)
        fig.add_annotation(x=1, y=0.5, xref=f"x{i if i > 1 else ''} domain", yref=f"y{i if i > 1 else ''} domain",
                           text=f"<b>{r['difference']:+.4f}</b> [{r['ci95_low']:+.4f}, {r['ci95_high']:+.4f}]<br>"
                                f"{r['result']}", showarrow=False, xanchor="left", align="left",
                           font=dict(size=13, color=colour))
        fig.update_xaxes(range=[-span, span], zeroline=False, row=i, col=1, tickfont=dict(size=12))
        fig.update_yaxes(visible=False, range=[-1, 1], row=i, col=1)
    for annotation in fig.layout.annotations[:n]:
        annotation.update(x=0, xanchor="left", font=dict(size=14, color=INK))
    fig.update_layout(title="<b>The four pre-registered hypotheses</b> (test 2021–2025, paired block bootstrap, "
                            "95% intervals; green band: the side where the forecast is better)",
                      height=140 + 125 * n, width=1150, showlegend=False, margin=dict(l=30, r=300, t=80, b=40))
    return fig


# ---------------------------------------------------------------------------
# Error and interval coverage by Kp level, RMSE by year.
# ---------------------------------------------------------------------------
def rmse_by_level(table):
    d = table.set_index(table.columns[0])
    d = d.loc[d.mean(axis=1).sort_values().index]
    fig = go.Figure(go.Heatmap(
        z=d.to_numpy(), x=list(d.columns), y=list(d.index), colorscale=[[0, "#fdf1e8"], [0.35, "#f19a6c"],
                                                                      [0.7, "#c0391f"], [1, "#5a0f08"]],
        text=np.round(d.to_numpy(), 2), texttemplate="%{text:.2f}", textfont=dict(size=13), xgap=2, ygap=2,
        hovertemplate="%{y}<br>observed Kp %{x}<br>RMSE %{z:.3f}<extra></extra>",
        colorbar=dict(title=dict(text="RMSE<br>of Kp"), thickness=16)))
    fig.update_layout(title="<b>Error by storm level</b>: RMSE of Kp for each observed Kp level (test 2021–2025)",
                      height=110 + 40 * len(d), width=1050, margin=dict(l=20, r=20, t=60, b=60),
                      xaxis=dict(title="observed Kp of the target block", side="bottom", showgrid=False),
                      yaxis=dict(title=None, autorange="reversed", showgrid=False, tickfont=dict(size=13)))
    return fig


def coverage_by_level(table, selected=("GRU, seed ensemble", "LightGBM", "PatchTST")):
    d = table.set_index(table.columns[0])
    levels = list(d.columns)
    fig = go.Figure()
    fig.add_hrect(y0=0.78, y1=0.82, fillcolor="rgba(0,135,108,.10)", line_width=0)
    fig.add_hline(y=0.8, line=dict(color="#00876c", width=2, dash="dash"),
                  annotation=dict(text="nominal 80%", font=dict(size=13, color="#00876c"), xanchor="right", x=1,
                                  yanchor="bottom"))
    palette = {"GRU, seed ensemble": GRU, "LightGBM": LGBM, "PatchTST": "#8e44ad"}
    for name in d.index:
        chosen = name in selected
        fig.add_scatter(x=levels, y=d.loc[name], mode="lines+markers", name=name, showlegend=chosen,
                        line=dict(color=palette.get(name, "#868b98"), width=3.2 if chosen else 1.4),
                        marker=dict(size=10 if chosen else 6, color=palette.get(name, "#868b98")),
                        hovertemplate=f"<b>{name}</b><br>%{{x}}: coverage %{{y:.1%}}<extra></extra>")
    fig.update_layout(title="<b>Coverage of the 80% interval by observed Kp level</b> (test 2021–2025)", height=480,
                      xaxis=dict(title="observed Kp of the target block"),
                      yaxis=dict(title="share of observations inside the interval", tickformat=".0%", range=[0.3, 0.95]),
                      legend=dict(orientation="h", y=-0.22, x=0))
    fig.add_annotation(x=1, y=1.02, xref="paper", yref="paper", showarrow=False, xanchor="right", yanchor="bottom",
                       text="grey: the other interval forecasts", font=dict(size=12, color=MUTED))
    return fig


def rmse_by_year(table, selected=("GRU, seed ensemble", "LightGBM", "Persistence")):
    d = table.set_index("forecast")
    years = list(d.columns)
    palette = {"GRU, seed ensemble": GRU, "LightGBM": LGBM, "Persistence": PERSIST}
    fig = go.Figure()
    fig.add_vrect(x0=4.5, x1=5.5, fillcolor="rgba(37,125,224,.07)", line_width=0,
                  annotation=dict(text="holdout year", font=dict(size=13, color=MUTED), yanchor="top", y=1))
    for name in d.index:
        chosen = name in selected
        fig.add_scatter(x=list(range(len(years))), y=d.loc[name], mode="lines+markers", name=name, showlegend=chosen,
                        line=dict(color=palette.get(name, "#868b98"), width=3.2 if chosen else 1.4,
                                  dash="dot" if name == "Persistence" else "solid"),
                        marker=dict(size=10 if chosen else 6, color=palette.get(name, "#868b98")),
                        customdata=years, hovertemplate=f"<b>{name}</b><br>%{{customdata}}: RMSE %{{y:.3f}}<extra></extra>")
    fig.update_layout(title="<b>RMSE of Kp in every year</b> (2021–2025 test, 2026 holdout; lower is better)",
                      height=480, xaxis=dict(title=None, tickvals=list(range(len(years))), ticktext=years),
                      yaxis=dict(title="RMSE of Kp"), legend=dict(orientation="h", y=-0.15, x=0))
    fig.add_annotation(x=1, y=1.02, xref="paper", yref="paper", showarrow=False, xanchor="right", yanchor="bottom",
                       text="grey: the other forecasts", font=dict(size=12, color=MUTED))
    return fig
