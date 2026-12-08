"""Verification diagrams of the final comparison, computed from the real forecasts of all models.

Murphy diagrams (Ehm et al. 2016), Taylor diagram (Taylor 2001), CORP reliability diagrams with the
MCB-DSC-UNC decomposition of the Brier score (Dimitriadis, Gneiting & Jordan 2021) and the performance
diagram for warnings (Roebber 2009). Every figure is interactive and computed from the evaluation file.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from .theme import GRID, GRU, INK, LGBM, MUTED, PERSISTENCE

# Colour-blind-safe colours for the forecasts a visitor selects; the rest are drawn in grey.
SELECTED = [GRU, LGBM, "#00a886", "#8e44ad", "#b8860b", "#d62f86"]
FIXED = {"GRU, seed ensemble": GRU, "LightGBM": LGBM}
STORM_KP = 14 / 3


def colours(names, selected):
    """A colour for every forecast: fixed for GRU and LightGBM, palette for other selected ones, grey else."""
    palette = [c for c in SELECTED if c not in FIXED.values()]
    out, k = {}, 0
    for name in names:
        if name in FIXED:
            out[name] = FIXED[name]
        elif name in selected:
            out[name] = palette[k % len(palette)]
            k += 1
        else:
            out[name] = "#868b98"
    return out


def subset(evaluation, period):
    """Rows of one period: 'test_2021_2025', 'holdout_2026' or 'all'."""
    return evaluation if period == "all" else evaluation[evaluation["period"] == period]


def column(evaluation, key, field):
    name = f"{key}__{field}"
    return evaluation[name].to_numpy(np.float64) if name in evaluation else None


# ---------------------------------------------------------------------------
# Murphy diagrams: mean elementary scores over all thresholds theta.
# ---------------------------------------------------------------------------
def murphy_kp(evaluation, forecasts, thresholds=np.arange(0.0, 9.001, 0.05)):
    """Elementary score of the mean (Ehm et al. 2016): |1{y < t} - 1{x < t}| |y - t|, averaged per t."""
    y = evaluation["observed_kp"].to_numpy(np.float64)
    out = {}
    for name, key in forecasts.items():
        x = column(evaluation, key, "kp")
        below_y, below_x = y[:, None] < thresholds[None, :], x[:, None] < thresholds[None, :]
        out[name] = (np.abs(below_y.astype(float) - below_x) * np.abs(y[:, None] - thresholds[None, :])).mean(axis=0)
    return thresholds, out


def murphy_probability(evaluation, forecasts, thresholds=np.geomspace(1e-3, 0.99, 160)):
    """Elementary score of a probability: t if no storm and p > t, 1 - t if storm and p <= t, averaged per t."""
    event = evaluation["storm"].to_numpy(bool)
    out = {}
    for name, key in forecasts.items():
        p = column(evaluation, key, "storm_probability")
        if p is None:
            continue
        above = p[:, None] > thresholds[None, :]
        out[name] = np.where(event[:, None], (1 - thresholds) * ~above, thresholds * above).mean(axis=0)
    return thresholds, out


def murphy_figure(thresholds, scores, selected, title, x_title, relative_to=None, log_x=False, storm_line=False):
    """One line per forecast (selected ones in colour, the others in grey for context).

    With relative_to, only the selected forecasts are drawn, as the difference to that forecast
    (below zero = better), so the small differences between the best models stay readable.
    """
    names = list(scores)
    colour = colours(names, selected)
    base = scores.get(relative_to) if relative_to else None
    fig = go.Figure()
    if base is not None:
        order = [n for n in names if n in selected and n != relative_to]
    else:
        order = [n for n in names if n not in selected] + [n for n in names if n in selected]
    for name in order:
        values = scores[name] - base if base is not None else scores[name]
        chosen = name in selected
        fig.add_scatter(x=thresholds, y=values, mode="lines", name=name, showlegend=True,
                        line=dict(color=colour[name], width=3.2 if chosen else 1.8),
                        hovertemplate=f"<b>{name}</b><br>threshold %{{x:.3g}}<br>score %{{y:.4f}}<extra></extra>")
    if base is not None:
        fig.add_hline(y=0, line=dict(color=colour.get(relative_to, INK), width=2.4),
                      annotation=dict(text=f"{relative_to}", font=dict(size=13, color=colour.get(relative_to, INK)),
                                      xanchor="right", x=1, yanchor="bottom"))
        fig.add_annotation(xref="paper", yref="paper", x=0.01, y=0.02, showarrow=False, xanchor="left",
                           text=f"below zero: better than {relative_to}", font=dict(size=13, color=INK))
    if storm_line:
        fig.add_vline(x=STORM_KP, line=dict(color="#c62828", width=1.6, dash="dash"),
                      annotation=dict(text="storm level (Kp 5−)", font=dict(size=13, color="#c62828")))
    fig.update_layout(title=f"<b>{title}</b>", height=500, hovermode="closest",
                      xaxis=dict(title=x_title, type="log" if log_x else "linear"),
                      yaxis=dict(title="difference in mean elementary score" if base is not None
                                 else "mean elementary score (lower is better)", rangemode="tozero" if base is None
                                 else "normal"),
                      legend=dict(orientation="v", x=1.01, y=1, yanchor="top", font=dict(size=13)),
                      margin=dict(r=40, b=70))
    return fig


# ---------------------------------------------------------------------------
# Taylor diagram: correlation, standard deviation and centred RMS difference in one plot.
# ---------------------------------------------------------------------------
def taylor_statistics(evaluation, forecasts):
    y = evaluation["observed_kp"].to_numpy(np.float64)
    rows = []
    for name, key in forecasts.items():
        x = column(evaluation, key, "kp")
        r = np.corrcoef(x, y)[0, 1]
        sd_ratio = x.std() / y.std()
        crmsd = np.sqrt(np.mean(((x - x.mean()) - (y - y.mean())) ** 2)) / y.std()
        rows.append({"forecast": name, "correlation": r, "normalised standard deviation": sd_ratio,
                     "normalised centred RMS difference": crmsd})
    return pd.DataFrame(rows).set_index("forecast")


def taylor_figure(stats, selected, title="Taylor diagram of Kp, test 2021–2025"):
    names = list(stats.index)
    colour = colours(names, selected)
    r_max = max(1.2, float(stats["normalised standard deviation"].max()) * 1.08)
    fig = go.Figure()
    # centred RMS difference arcs around the observation point (1, 0)
    for c in (0.2, 0.4, 0.6, 0.8, 1.0):
        phi = np.linspace(0, np.pi, 400)
        x, yv = 1 + c * np.cos(phi), c * np.sin(phi)
        r, th = np.hypot(x, yv), np.degrees(np.arctan2(yv, x))
        ok = (r <= r_max) & (th >= 0) & (th <= 90)
        fig.add_scatterpolar(r=r[ok], theta=th[ok], mode="lines", line=dict(color="#7fb08a", width=1.2, dash="dot"),
                             showlegend=False, hoverinfo="skip")
        if ok.any():
            k = np.flatnonzero(ok)[len(np.flatnonzero(ok)) // 2]
            fig.add_scatterpolar(r=[r[k]], theta=[th[k]], mode="text", text=[f"{c:g}"], showlegend=False,
                                 textfont=dict(size=12, color="#3f7d4c"), hoverinfo="skip")
    # standard deviation of the observations
    fig.add_scatterpolar(r=np.ones(91), theta=np.arange(91), mode="lines", showlegend=False, hoverinfo="skip",
                         line=dict(color=INK, width=1.2, dash="dash"))
    fig.add_scatterpolar(r=[1], theta=[0], mode="markers", name="observed Kp",
                         marker=dict(symbol="star", size=20, color=INK, line=dict(color="white", width=1)),
                         hovertemplate="observed Kp<extra></extra>")
    order = [n for n in names if n not in selected] + [n for n in names if n in selected]
    for name in order:
        s = stats.loc[name]
        chosen = name in selected
        fig.add_scatterpolar(
            r=[s["normalised standard deviation"]], theta=[np.degrees(np.arccos(s["correlation"]))],
            mode="markers", name=name, showlegend=True,
            marker=dict(size=16 if chosen else 11, color=colour[name], line=dict(color="white", width=1.5)),
            hovertemplate=(f"<b>{name}</b><br>correlation {s['correlation']:.3f}<br>"
                           f"standard deviation {s['normalised standard deviation']:.3f} × observed<br>"
                           f"centred RMS difference {s['normalised centred RMS difference']:.3f}<extra></extra>"))
    correlations = [0, 0.2, 0.4, 0.6, 0.7, 0.8, 0.9, 0.95, 0.99, 1.0]
    fig.update_layout(
        title=dict(text=f"<b>{title}</b>", x=0.02), width=980, height=680,
        margin=dict(l=60, r=20, t=70, b=110),
        legend=dict(orientation="v", x=0.68, y=0.95, yanchor="top", font=dict(size=13)),
        polar=dict(sector=[0, 90], bgcolor="white", domain=dict(x=[0.0, 0.64], y=[0.0, 0.94]),
                   radialaxis=dict(range=[0, r_max], title=dict(text="standard deviation (× observed)",
                                                                font=dict(size=14, color=INK)),
                                   gridcolor=GRID, tickfont=dict(size=13, color=INK), linecolor="#8a8f9c"),
                   angularaxis=dict(tickvals=[float(np.degrees(np.arccos(c))) for c in correlations],
                                    ticktext=[f"{c:g}" for c in correlations], direction="counterclockwise",
                                    rotation=0, gridcolor=GRID, tickfont=dict(size=13, color=INK),
                                    linecolor="#8a8f9c")))
    fig.add_annotation(x=0.505, y=0.79, xref="paper", yref="paper", showarrow=False, textangle=-45,
                       text="<b>correlation</b>", font=dict(size=15, color=INK))
    fig.add_annotation(x=0, y=-0.15, xref="paper", yref="paper", showarrow=False, xanchor="left", align="left",
                       text="green dotted arcs: centred RMS difference (× observed standard deviation)<br>"
                            "black dashed arc: standard deviation of the observations; star: observed Kp",
                       font=dict(size=12, color="#3f7d4c"))
    return fig


# ---------------------------------------------------------------------------
# CORP reliability diagram and the MCB-DSC-UNC decomposition of the Brier score.
# ---------------------------------------------------------------------------
def pav(p, event):
    """Pool-adjacent-violators: the isotonic (non-decreasing) recalibration of p, as in CORP."""
    order = np.argsort(p, kind="mergesort")
    values, weights, ends = [], [], []
    for i, e in enumerate(event[order].astype(float)):
        values.append(e), weights.append(1.0), ends.append(i)
        while len(values) > 1 and values[-2] > values[-1]:
            w = weights[-2] + weights[-1]
            values[-2] = (values[-2] * weights[-2] + values[-1] * weights[-1]) / w
            weights[-2], ends[-2] = w, ends[-1]
            values.pop(), weights.pop(), ends.pop()
    fitted = np.empty(len(p))
    start = 0
    for v, end in zip(values, ends):
        fitted[order[start:end + 1]] = v
        start = end + 1
    return fitted


def corp(evaluation, forecasts):
    """Recalibrated probabilities and the Brier score decomposition BS = MCB - DSC + UNC per forecast."""
    event = evaluation["storm"].to_numpy(bool)
    unc = np.mean((event.mean() - event) ** 2)
    curves, rows = {}, []
    for name, key in forecasts.items():
        p = column(evaluation, key, "storm_probability")
        if p is None:
            continue
        recalibrated = pav(p, event)
        bs, bs_rc = np.mean((p - event) ** 2), np.mean((recalibrated - event) ** 2)
        curves[name] = (p, recalibrated)
        rows.append({"forecast": name, "Brier score": bs, "MCB (miscalibration)": bs - bs_rc,
                     "DSC (discrimination)": unc - bs_rc, "UNC (uncertainty)": unc,
                     "Brier skill score": 1 - bs / unc})
    return curves, pd.DataFrame(rows).set_index("forecast")


def reliability_figure(curves, table, name, colour=GRU):
    """CORP reliability diagram: the isotonic recalibration of the forecast probabilities."""
    p, recalibrated = curves[name]
    order = np.argsort(p)
    s = table.loc[name]
    fig = go.Figure()
    fig.add_scatter(x=[0, 1], y=[0, 1], mode="lines", line=dict(color=INK, width=1.4, dash="dash"),
                    name="perfect calibration", hoverinfo="skip")
    fig.add_scatter(x=p[order], y=recalibrated[order], mode="lines", line=dict(color=colour, width=3.2, shape="hv"),
                    name="observed storm frequency (CORP, isotonic)",
                    hovertemplate="forecast %{x:.3f}<br>observed frequency %{y:.3f}<extra></extra>")
    fig.add_annotation(x=0.02, y=0.98, xref="paper", yref="paper", showarrow=False, xanchor="left", yanchor="top",
                       align="left", bgcolor="rgba(255,255,255,.92)", bordercolor="#8a8f9c", borderwidth=1,
                       text=(f"<b>Brier score {s['Brier score']:.4f}</b><br>MCB (miscalibration) "
                             f"{s['MCB (miscalibration)']:.4f}<br>DSC (discrimination) {s['DSC (discrimination)']:.4f}"
                             f"<br>UNC (uncertainty) {s['UNC (uncertainty)']:.4f}<br>Brier skill score "
                             f"{s['Brier skill score']:.3f}"), font=dict(size=13, color=INK))
    fig.update_layout(title=f"<b>Reliability of the storm probability</b>: {name}", height=540,
                      xaxis=dict(title="forecast probability of a storm (Kp ≥ 5−)", range=[0, 1]),
                      yaxis=dict(title="observed storm frequency", range=[0, 1.02]), legend=dict(y=-0.18))
    return fig


def probability_histogram(curves, name, colour=GRU):
    """How often each storm probability was forecast (logarithmic count axis)."""
    p, _ = curves[name]
    counts, edges = np.histogram(p, bins=np.linspace(0, 1, 51))
    fig = go.Figure(go.Bar(x=(edges[:-1] + edges[1:]) / 2, y=np.where(counts > 0, counts, np.nan), width=0.018,
                           marker=dict(color=colour, line=dict(color="white", width=0.5)),
                           hovertemplate="probability %{x:.2f}<br>%{y:,} forecasts<extra></extra>"))
    fig.update_layout(title=f"<b>How often each storm probability was forecast</b>: {name}", height=300,
                      xaxis=dict(title="forecast probability of a storm", range=[0, 1]),
                      yaxis=dict(title="forecasts", type="log"), margin=dict(b=60), showlegend=False)
    return fig


def mcb_dsc_figure(table, selected):
    """Every forecast as a point (MCB, DSC); parallel lines join equal Brier skill (DSC - MCB) / UNC."""
    names = list(table.index)
    colour = colours(names, selected)
    unc = float(table["UNC (uncertainty)"].iloc[0])
    x_top = float(table["MCB (miscalibration)"].max()) * 1.25
    y_top = float(table["DSC (discrimination)"].max()) * 1.18
    fig = go.Figure()
    for skill in (0.0, 0.1, 0.2, 0.3, 0.4):   # Brier skill = (DSC - MCB) / UNC
        xs = np.array([0, x_top])
        fig.add_scatter(x=xs, y=xs + skill * unc, mode="lines", line=dict(color="#9aa0ad", width=1.1, dash="dot"),
                        showlegend=False, hoverinfo="skip")
        if x_top + skill * unc < y_top:
            fig.add_annotation(x=x_top, y=x_top + skill * unc, text=f"Brier skill {skill:.1f}", showarrow=False,
                               font=dict(size=12, color=MUTED), xanchor="right", yanchor="bottom")
    for name in [n for n in names if n not in selected] + [n for n in names if n in selected]:
        s = table.loc[name]
        chosen = name in selected
        fig.add_scatter(x=[s["MCB (miscalibration)"]], y=[s["DSC (discrimination)"]],
                        mode="markers+text" if chosen else "markers", text=[f"  {name}"] if chosen else None,
                        textposition="middle right", textfont=dict(size=13, color=INK),
                        marker=dict(size=16 if chosen else 11, color=colour[name], line=dict(color="white", width=1.5)),
                        name=name, showlegend=False,
                        hovertemplate=(f"<b>{name}</b><br>MCB {s['MCB (miscalibration)']:.4f}<br>"
                                       f"DSC {s['DSC (discrimination)']:.4f}<br>Brier skill {s['Brier skill score']:.3f}"
                                       "<extra></extra>"))
    fig.update_layout(title="<b>Calibration against discrimination</b> of the storm probability (top left is best)",
                      height=560, xaxis=dict(title="MCB: miscalibration (lower is better)", range=[0, x_top]),
                      yaxis=dict(title="DSC: discrimination (higher is better)", range=[0, y_top]),
                      margin=dict(l=80, r=40))
    return fig


# ---------------------------------------------------------------------------
# Performance diagram of the storm warnings.
# ---------------------------------------------------------------------------
def warning_scores(evaluation, forecasts):
    event = evaluation["storm"].to_numpy(bool)
    rows = []
    for name, key in forecasts.items():
        if f"{key}__warning" not in evaluation:
            continue
        w = evaluation[f"{key}__warning"].to_numpy(bool)
        tp, fp, fn = np.sum(w & event), np.sum(w & ~event), np.sum(~w & event)
        rows.append({"forecast": name, "POD": tp / (tp + fn), "success ratio": tp / (tp + fp),
                     "CSI": tp / (tp + fp + fn), "frequency bias": (tp + fp) / (tp + fn), "warnings": int(w.sum())})
    return pd.DataFrame(rows).set_index("forecast")


def performance_figure(scores, selected):
    names = list(scores.index)
    colour = colours(names, selected)
    sr = np.linspace(0.01, 1, 200)
    pod = np.linspace(0.01, 1, 200)
    SR, POD = np.meshgrid(sr, pod)
    csi = 1 / (1 / SR + 1 / POD - 1)
    fig = go.Figure(go.Contour(x=sr, y=pod, z=csi, contours=dict(start=0.1, end=0.9, size=0.1, coloring="fill",
                                                                 showlabels=True, labelfont=dict(size=12, color=INK)),
                               colorscale=[[0, "#ffffff"], [1, "#c9ddf2"]], showscale=False, line=dict(width=0.8,
                               color="#8fb3d9"), hoverinfo="skip", name="CSI"))
    for bias in (0.5, 0.8, 1.0, 1.3, 2.0):
        x = np.linspace(0.01, 1, 50)
        yv = bias * x
        ok = yv <= 1
        fig.add_scatter(x=x[ok], y=yv[ok], mode="lines", line=dict(color=MUTED, width=1, dash="dash"),
                        showlegend=False, hoverinfo="skip")
        fig.add_annotation(x=min(1, 1 / bias) * 0.98, y=min(1, bias) * 0.98, text=f"bias {bias:g}", showarrow=False,
                           font=dict(size=11, color=MUTED), xanchor="right", yanchor="top")
    for name in names:
        s = scores.loc[name]
        fig.add_scatter(x=[s["success ratio"]], y=[s["POD"]], mode="markers", name=name,
                        marker=dict(size=16 if name in selected else 11, color=colour[name],
                                    line=dict(color="white", width=1.5)),
                        hovertemplate=(f"<b>{name}</b><br>POD {s['POD']:.3f}<br>success ratio {s['success ratio']:.3f}"
                                       f"<br>CSI {s['CSI']:.3f}<br>frequency bias {s['frequency bias']:.2f}"
                                       "<extra></extra>"))
    fig.update_layout(title=dict(text="<b>Performance diagram</b> of the storm warnings (top right is best)", x=0.02),
                      width=1000, height=680,
                      xaxis=dict(title="success ratio (1 − false alarm ratio)", range=[0, 1], showgrid=False,
                                 domain=[0, 0.62]),
                      yaxis=dict(title="probability of detection (POD)", range=[0, 1], showgrid=False),
                      legend=dict(orientation="v", x=0.66, y=1, yanchor="top", font=dict(size=13)),
                      margin=dict(l=70, r=20, t=60, b=70))
    return fig
