"""Why this forecast? Attribution of one GRU ensemble forecast to its inputs.

Seven input groups: the five solar wind quantities over the whole 3-hour window, the Kp of the
last completed block, and the season and time of day of the target block. A group is "switched
off" by setting it to its training mean (the scaler mean of the network, i.e. an average input);
missing minutes stay missing, so the masks the network sees never change.

1. Shapley values (Shapley 1953), computed exactly over all 2^7 = 128 combinations of switched-on
   groups: the fair share of each group in the difference between this forecast and the forecast
   for average inputs. They add up exactly: average forecast + sum of shares = this forecast.
2. Occlusion in time: one quantity in one 30-minute part of the window is set to its mean and the
   forecast is run again; the change shows where in the window the forecast came from.
"""
from __future__ import annotations

from itertools import combinations
from math import factorial

import numpy as np
import plotly.graph_objects as go

from . import model, theme

SEGMENT_MINUTES = 30
QUANTITIES = {"bz_gsm": "Bz (north-south field)", "by_gsm": "By (east-west field)",
              "b_mag": "|B| (field strength)", "speed": "speed", "density": "density"}
GROUPS = tuple(QUANTITIES) + ("kp_input", "calendar")
GROUP_LABELS = {**QUANTITIES, "kp_input": "Kp of the last block", "calendar": "season and time of day"}
RAISES, LOWERS = "#c2410c", "#2166ac"          # orange raises the forecast, blue lowers it (colour-blind safe)
TOTAL = "#3b4050"
DIVERGING = [[0.0, "#163f74"], [0.18, "#2166ac"], [0.38, "#92c5de"], [0.5, "#f2f2f2"],
             [0.62, "#f4a582"], [0.82, "#c2410c"], [1.0, "#7a2306"]]


def training_means(ensemble):
    """Training means of the raw channels and of the static inputs (identical in all three members)."""
    scalers = [m.s for m in ensemble.members]
    for s in scalers[1:]:
        if not (np.allclose(s["value_mean"], scalers[0]["value_mean"])
                and np.allclose(s["static_mean"], scalers[0]["static_mean"])):
            raise ValueError("The members were trained with different input means.")
    vm = dict(zip(model.VALUE_CHANNELS, np.asarray(scalers[0]["value_mean"], dtype=np.float64)))
    return {"bz_gsm": vm["bz_gsm"], "speed": vm["speed"], "density": float(np.expm1(vm["log_density"])),
            "by_gsm": vm["by_gsm"], "b_mag": float(np.expm1(vm["log_b_mag"])),
            "static": np.asarray(scalers[0]["static_mean"], dtype=np.float64)}


def _set_to_mean(raw, filled, name, value, minutes=slice(None)):
    """Replace one quantity by its mean in the observed (and gap-filled) minutes; missing stays missing."""
    c = model.RAW_CHANNELS.index(name)
    part = raw[minutes, c]
    raw[minutes, c] = np.where(np.isfinite(part), value, np.nan)
    if name in model.POLICY_CHANNELS:
        p = model.POLICY_CHANNELS.index(name)
        part = filled[minutes, p]
        filled[minutes, p] = np.where(np.isfinite(part), value, np.nan)


def _check_window(raw, filled):
    raw, filled = np.asarray(raw, dtype=np.float64), np.asarray(filled, dtype=np.float64)
    if raw.shape != (model.WINDOW, len(model.RAW_CHANNELS)) or filled.shape != (model.WINDOW, len(model.POLICY_CHANNELS)):
        raise ValueError("Expected one window: raw (180, 5) and filled (180, 3).")
    return raw, filled


def attribution(ensemble, raw, filled, last_kp, target_block):
    """Exact Shapley shares of the 7 input groups in one ensemble forecast (Kp and 90% quantile).

    raw (180, 5), filled (180, 3): one window as the forecast uses it; last_kp: Kp of the last
    completed block; target_block: start of the target block (UTC).
    """
    raw, filled = _check_window(raw, filled)
    means = training_means(ensemble)
    real_static = model.static_inputs([last_kp], [target_block])[0].astype(np.float64)
    n = len(GROUPS)
    coalitions = [frozenset(c) for size in range(n + 1) for c in combinations(range(n), size)]
    raws, filleds, statics = [], [], []
    for on in coalitions:
        r, f, s = raw.copy(), filled.copy(), real_static.copy()
        for i, group in enumerate(GROUPS):
            if i in on:
                continue
            if group == "kp_input":
                s[0] = means["static"][0]
            elif group == "calendar":
                s[1:] = means["static"][1:]
            else:
                _set_to_mean(r, f, group, means[group])
        raws.append(r), filleds.append(f), statics.append(s)
    values, masks = model.build_inputs(np.stack(raws), np.stack(filleds))
    forecast, members = ensemble.predict(values, masks, np.stack(statics).astype(np.float32))
    index = {c: k for k, c in enumerate(coalitions)}
    weight = [factorial(size) * factorial(n - size - 1) / factorial(n) for size in range(n)]
    shares = {}
    for output in ("kp", "q90"):
        v = np.asarray(forecast[output], dtype=np.float64)
        shares[output] = np.array([sum(weight[len(c)] * (v[index[c | {i}]] - v[index[c]])
                                       for c in coalitions if i not in c) for i in range(n)])
    full, empty = index[frozenset(range(n))], index[frozenset()]
    return {"groups": GROUPS, "shares": shares,
            "forecast": {k: float(forecast[k][full]) for k in ("kp", "q90")},
            "average": {k: float(forecast[k][empty]) for k in ("kp", "q90")},
            "members": {seed: float(members[seed]["kp"][full]) for seed in members},
            "last_kp": float(last_kp), "mean_kp": float(means["static"][0])}


def occlusion_in_time(ensemble, raw, filled, last_kp, target_block):
    """Change of the forecast Kp when one quantity in one 30-minute part of the window is set to its
    mean: (5, 6) matrix, quantities x parts (oldest first). Positive: that part raised the forecast."""
    raw, filled = _check_window(raw, filled)
    means = training_means(ensemble)
    n_seg = model.WINDOW // SEGMENT_MINUTES
    raws, filleds = [raw], [filled]
    for name in QUANTITIES:
        for k in range(n_seg):
            r, f = raw.copy(), filled.copy()
            _set_to_mean(r, f, name, means[name], slice(k * SEGMENT_MINUTES, (k + 1) * SEGMENT_MINUTES))
            raws.append(r), filleds.append(f)
    values, masks = model.build_inputs(np.stack(raws), np.stack(filleds))
    static = model.static_inputs([last_kp] * len(raws), [target_block] * len(raws))
    kp = np.asarray(ensemble.predict(values, masks, static)[0]["kp"], dtype=np.float64)
    matrix = (kp[0] - kp[1:]).reshape(len(QUANTITIES), n_seg)
    segments = [f"{-model.WINDOW + k * SEGMENT_MINUTES} to {-model.WINDOW + (k + 1) * SEGMENT_MINUTES}"
                for k in range(n_seg)]
    return {"matrix": matrix, "segments": segments, "forecast": float(kp[0])}


def summary(result, output="kp", top=3):
    """The largest shares in words, e.g. 'Bz (north-south field) raised the forecast by 1.20'."""
    shares = result["shares"][output]
    order = np.argsort(-np.abs(shares))[:top]
    return [f"{GROUP_LABELS[GROUPS[i]]} {'raised' if shares[i] > 0 else 'lowered'} the forecast by {abs(shares[i]):.2f}"
            for i in order if abs(shares[i]) >= 0.01]


def waterfall(result, output="kp", threshold=None, title=None):
    """From the forecast for average inputs, each group's share, to this forecast (largest share first)."""
    shares = result["shares"][output]
    order = np.argsort(-np.abs(shares))
    start, end = result["average"][output], result["forecast"][output]
    name = "Kp" if output == "kp" else "90% quantile of Kp"
    labels = ["average inputs"] + [GROUP_LABELS[GROUPS[i]] for i in order] + ["this forecast"]
    figure = go.Figure(go.Waterfall(
        orientation="h", y=labels, x=[start] + [shares[i] for i in order] + [end],
        measure=["absolute"] + ["relative"] * len(order) + ["total"], base=0,
        text=[f"{start:.2f}"] + [f"{shares[i]:+.2f}" for i in order] + [f"{end:.2f}"], textposition="outside",
        textfont=dict(size=13, color=theme.INK), cliponaxis=False,
        increasing=dict(marker=dict(color=RAISES)), decreasing=dict(marker=dict(color=LOWERS)),
        totals=dict(marker=dict(color=TOTAL)), connector=dict(line=dict(color="#8a8f9c", width=1, dash="dot")),
        hovertemplate="%{y}: %{text}<extra></extra>"))
    path = start + np.concatenate([[0.0], np.cumsum(shares[order])])
    top = max(float(path.max()), end)
    if threshold is not None:
        figure.add_vline(x=threshold, line=dict(color=theme.WARNING, width=2, dash="dash"))
        figure.add_annotation(x=threshold, y=1, yref="paper", yanchor="bottom", xanchor="center", showarrow=False,
                              text=f"warning threshold {threshold:.2f}", font=dict(color=theme.WARNING, size=13))
        top = max(top, threshold)
    figure.update_layout(
        title=dict(text=title or f"<b>Why this forecast?</b> Share of each input in the {name} (exact Shapley values)",
                   y=0.98, yanchor="top"),
        width=1000, height=190 + 46 * len(labels), showlegend=False, margin=dict(l=20, r=40, t=90, b=110),
        xaxis=dict(title=name, range=[0, top + 0.12 * max(top, 1.0)]),
        yaxis=dict(autorange="reversed", showgrid=False))
    figure.add_annotation(text="orange: raised the forecast; blue: lowered it; grey: the forecast for average inputs "
                               "(training mean of every input) and this forecast.",
                          xref="paper", yref="paper", x=0, xanchor="left", y=0, yanchor="top", yshift=-66,
                          showarrow=False, align="left", font=dict(size=12, color=theme.MUTED))
    return figure


def time_heatmap(occlusion, title=None):
    """Where in the 3-hour window the forecast came from: quantity x 30-minute part, change of Kp."""
    m = occlusion["matrix"]
    limit = max(float(np.abs(m).max()), 0.05)
    text = [[f"{v:+.2f}" for v in row] for row in m]
    figure = go.Figure(go.Heatmap(
        z=m, x=[f"{s} min" for s in occlusion["segments"]], y=list(QUANTITIES.values()), zmin=-limit, zmax=limit,
        colorscale=DIVERGING, xgap=2, ygap=2, text=text, texttemplate="%{text}",
        textfont=dict(size=13), colorbar=dict(title=dict(text="change<br>of Kp", side="top"), thickness=14, len=0.9),
        hovertemplate="%{y}, %{x}: %{text}<extra></extra>"))
    figure.update_layout(
        title=title or "<b>Where in the window the forecast came from</b>: change of Kp when one part is set to average",
        width=1000, height=430, margin=dict(l=20, r=30, t=70, b=110),
        xaxis=dict(title="minutes before the forecast is issued", showgrid=False, side="bottom"),
        yaxis=dict(showgrid=False, autorange="reversed"),
        annotations=[dict(text="orange: this part raised the forecast; blue: it lowered it. Each cell is tested on "
                               "its own, so the cells do not add up to the forecast.",
                          xref="paper", yref="paper", x=0, xanchor="left", y=0, yanchor="top", yshift=-62, showarrow=False,
                          align="left", font=dict(size=12, color=theme.MUTED))])
    return figure
