"""Storm events of the test years and the figures built on them.

A storm event is a run of consecutive 3-hour blocks with observed Kp >= 5- (NOAA G1). An event is
detected if a warning falls in one of its blocks, its onset is detected if the warning falls in its
first block, and a false-alarm episode is a run of consecutive warnings with no storm block within
two blocks (6 h) before or after it. These are the definitions of the final comparison.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from . import theme
from .theme import GRU, INK, LGBM, MUTED

BLOCK = pd.Timedelta(hours=3)
FALSE_ALARM_MARGIN_BLOCKS = 2
STORM_KP = 14 / 3
CLASSES = [(7.5, "G4–G5 (Kp ≥ 8)"), (6.5, "G3 (Kp 7)"), (5.5, "G2 (Kp 6)"), (-1, "G1 (Kp 5)")]


def _runs(times):
    """Runs of consecutive 3-hour blocks: list of index arrays into the sorted times."""
    times = pd.DatetimeIndex(times).as_unit("ns")
    if len(times) == 0:
        return []
    breaks = np.flatnonzero(np.diff(times.asi8) != BLOCK.value) + 1
    return np.split(np.arange(len(times)), breaks)


def storm_events(evaluation, forecasts):
    """One row per storm event with its size and, per forecast, detection, onset detection and delay (h)."""
    blocks = evaluation.sort_values("target_block_utc").reset_index(drop=True)
    storm_rows = np.flatnonzero(blocks["storm"].to_numpy(bool))
    rows = []
    for run in _runs(blocks["target_block_utc"].to_numpy()[storm_rows]):
        idx = storm_rows[run]
        peak = float(blocks["observed_kp"].iloc[idx].max())
        event = {"onset_utc": blocks["target_block_utc"].iloc[idx[0]], "blocks": len(idx), "max_kp": peak,
                 "class": next(label for limit, label in CLASSES if peak >= limit)}
        for name, key in forecasts.items():
            column = f"{key}__warning"
            if column not in blocks:
                continue
            warned = blocks[column].to_numpy(bool)[idx]
            event[f"{name} | detected"] = bool(warned.any())
            event[f"{name} | onset"] = bool(warned[0])
            event[f"{name} | delay_h"] = float(np.argmax(warned) * 3) if warned.any() else np.nan
        rows.append(event)
    return pd.DataFrame(rows)


def false_alarm_episodes(evaluation, key):
    """Runs of consecutive warnings without a storm block within two blocks before or after."""
    blocks = evaluation.sort_values("target_block_utc").reset_index(drop=True)
    times = pd.DatetimeIndex(blocks["target_block_utc"]).as_unit("ns")
    storm_times = set(times[blocks["storm"].to_numpy(bool)].asi8)
    warned = np.flatnonzero(blocks[f"{key}__warning"].to_numpy(bool))
    count = 0
    for run in _runs(times[warned]):
        first, last = times[warned[run[0]]], times[warned[run[-1]]]
        window = pd.date_range(first - FALSE_ALARM_MARGIN_BLOCKS * BLOCK, last + FALSE_ALARM_MARGIN_BLOCKS * BLOCK,
                               freq=BLOCK).as_unit("ns")
        count += not any(t in storm_times for t in window.asi8)
    return count


def event_summary(events, evaluation, forecasts):
    """Share of events and onsets detected, median delay and false-alarm episodes per forecast."""
    rows = []
    for name, key in forecasts.items():
        if f"{name} | detected" not in events:
            continue
        rows.append({"forecast": name, "events detected": events[f"{name} | detected"].mean(),
                     "onsets detected": events[f"{name} | onset"].mean(),
                     "median delay of detected events (h)": events[f"{name} | delay_h"].median(),
                     "false-alarm episodes": false_alarm_episodes(evaluation, key)})
    return pd.DataFrame(rows).set_index("forecast")


# ---------------------------------------------------------------------------
# Figures
# ---------------------------------------------------------------------------
def storm_calendar(evaluation):
    """Daily maximum of the observed Kp, one row per year (light = quiet, dark = storm)."""
    daily = (evaluation.assign(day=pd.to_datetime(evaluation["target_block_utc"]).dt.tz_convert("UTC").dt.normalize())
             .groupby("day")["observed_kp"].max())
    years = sorted(daily.index.year.unique())
    z = np.full((len(years), 366), np.nan)
    text = np.full((len(years), 366), "", dtype=object)
    for day, kp in daily.items():
        row, col = years.index(day.year), day.dayofyear - 1
        z[row, col] = kp
        text[row, col] = f"{day:%d %b %Y}: Kp {theme.kp_label(kp)} ({kp:.2f}), {theme.g_class(kp)[1]}"
    months = pd.date_range("2024-01-01", periods=12, freq="MS")
    fig = go.Figure(go.Heatmap(
        z=z, x=np.arange(1, 367), y=[str(y) for y in years], customdata=text, zmin=0, zmax=9,
        colorscale=theme.KP_SCALE, xgap=1, ygap=4, hovertemplate="%{customdata}<extra></extra>",
        colorbar=dict(title=dict(text="highest Kp<br>of the day", font=dict(size=13)), tickvals=list(range(10)),
                      len=0.9, thickness=16)))
    fig.update_layout(title="<b>Storm calendar</b>: highest observed Kp of every day, test 2021–2025 and 2026",
                      height=120 + 62 * len(years), margin=dict(l=70, r=30, t=60, b=50),
                      xaxis=dict(title=None, tickvals=[m.dayofyear for m in months],
                                 ticktext=[f"{m:%b}" for m in months], showgrid=False, range=[0.5, 366.5]),
                      yaxis=dict(title=None, autorange="reversed", showgrid=False, tickfont=dict(size=14)))
    return fig


def storm_ridgeline(evaluation, events, n=12, hours_before=24, hours_after=60):
    """The n strongest storms one above the other: observed Kp per block as bars in the colour of the
    Kp scale, and the GRU forecast as a line. Every row is drawn at 0.62 of the Kp scale, so rows never overlap."""
    blocks = evaluation.set_index(pd.DatetimeIndex(evaluation["target_block_utc"])).sort_index()
    top = events.sort_values(["max_kp", "blocks"], ascending=False).head(n).sort_values("onset_utc")
    scale, spacing = 0.62, 6.4
    fig = go.Figure()
    for i, (_, event) in enumerate(top.iloc[::-1].iterrows()):
        offset = i * spacing
        onset = pd.Timestamp(event["onset_utc"])
        part = blocks.loc[onset - pd.Timedelta(hours=hours_before): onset + pd.Timedelta(hours=hours_after)]
        hours = (part.index - onset).total_seconds() / 3600 + 1.5          # middle of each 3-hour block
        label = f"{onset:%d %b %Y}"
        observed, forecast = part["observed_kp"].to_numpy(), part["gru_ensemble__kp"].to_numpy()
        fig.add_hline(y=offset, line=dict(color="#c9ccd5", width=1))
        fig.add_hline(y=offset + STORM_KP * scale, line=dict(color="rgba(198,40,40,.55)", width=1, dash="dot"))
        fig.add_bar(x=hours, y=observed * scale, base=offset, width=2.7,
                    marker=dict(color=[theme.kp_colour(k) for k in observed], line=dict(width=0)),
                    name="observed Kp (colour: Kp scale)", showlegend=i == 0,
                    customdata=np.column_stack([observed, forecast]),
                    hovertemplate=(f"<b>{label}</b><br>%{{x:+.1f}} h from onset<br>observed Kp %{{customdata[0]:.2f}}"
                                   "<br>GRU forecast %{customdata[1]:.2f}<extra></extra>"))
        fig.add_scatter(x=hours, y=offset + forecast * scale, mode="lines", name="GRU seed ensemble",
                        line=dict(color=GRU, width=2.6), showlegend=i == 0, hoverinfo="skip")
        fig.add_annotation(x=hours_after + 3, y=offset + 1.6, text=f"<b>{label}</b>   max Kp {theme.kp_label(event['max_kp'])}",
                           showarrow=False, xanchor="left", font=dict(size=13, color=INK))
    fig.add_vline(x=0, line=dict(color=INK, width=1.6, dash="dash"))
    fig.add_annotation(x=0, y=-0.035, xref="x", yref="paper", text="<b>storm onset</b>", showarrow=False,
                       yanchor="top", font=dict(size=13, color=INK))
    fig.update_layout(title=f"<b>The {len(top)} strongest storms of the test years</b>, aligned at their onset",
                      height=200 + 66 * len(top), width=1150, barmode="overlay", bargap=0,
                      margin=dict(l=30, r=20, t=90, b=90),
                      xaxis=dict(title="hours from storm onset", range=[-hours_before - 1, hours_after + 44],
                                 tickvals=list(range(-24, hours_after + 1, 12)), showgrid=True),
                      yaxis=dict(visible=False, range=[-0.6, (len(top) - 1) * spacing + 9 * scale + 0.6]),
                      legend=dict(orientation="h", x=0, y=-0.09, yanchor="top"))
    fig.add_annotation(xref="paper", yref="paper", x=0, y=1.0, showarrow=False, xanchor="left", yanchor="bottom",
                       text="each row starts at Kp 0 (grey line); red dotted line: storm level Kp 5− of that row",
                       font=dict(size=13, color=MUTED))
    return fig


def detection_upset(events, names):
    """UpSet plot: how many storm events each combination of the chosen forecasts detected."""
    detected = pd.DataFrame({n: events[f"{n} | detected"] for n in names})
    combo = detected.apply(lambda r: tuple(r.to_numpy(bool)), axis=1)
    counts = combo.value_counts()
    counts = counts[[any(k) for k in counts.index]].sort_values(ascending=False)
    missed = int((~detected.any(axis=1)).sum())
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[0.62, 0.38], vertical_spacing=0.03)
    x = list(range(len(counts)))
    fig.add_bar(x=x, y=counts.to_numpy(), marker=dict(color=INK), text=counts.to_numpy(), textposition="outside",
                textfont=dict(size=13, color=INK), hovertemplate="%{y} storm events<extra></extra>", row=1, col=1)
    colour = {n: (GRU if n == "GRU, seed ensemble" else LGBM if n == "LightGBM" else INK) for n in names}
    for j, name in enumerate(names):
        y = len(names) - 1 - j
        fig.add_scatter(x=x, y=[y] * len(x), mode="markers", marker=dict(size=13, color="#dfe2e8"),
                        hoverinfo="skip", row=2, col=1)
        on = [i for i, k in enumerate(counts.index) if k[j]]
        fig.add_scatter(x=on, y=[y] * len(on), mode="markers", marker=dict(size=15, color=colour[name]),
                        hoverinfo="skip", row=2, col=1)
    for i, k in enumerate(counts.index):
        ys = [len(names) - 1 - j for j, v in enumerate(k) if v]
        if len(ys) > 1:
            fig.add_scatter(x=[i, i], y=[min(ys), max(ys)], mode="lines", line=dict(color=INK, width=2.5),
                            hoverinfo="skip", row=2, col=1)
    totals = detected.sum()
    fig.update_yaxes(title_text="storm events", row=1, col=1, rangemode="tozero", range=[0, counts.max() * 1.18])
    fig.update_yaxes(tickvals=list(range(len(names))), showgrid=False, row=2, col=1, range=[-0.6, len(names) - 0.4],
                     ticktext=[f"{n}  ({totals[n]})" for n in reversed(names)], tickfont=dict(size=13))
    fig.update_xaxes(showticklabels=False, showgrid=False, row=1, col=1)
    fig.update_xaxes(showticklabels=False, showgrid=False, row=2, col=1, title_text=(
        f"combinations of forecasts that detected the event; missed by all: {missed} of {len(events)} events"))
    fig.update_layout(title="<b>Which forecasts detected which storm events</b> (test 2021–2025)", showlegend=False,
                      height=520 + 26 * len(names), margin=dict(l=40, r=30, t=60, b=60))
    return fig


def warning_delay(events, names):
    """When the first warning came in the detected storm events: in the onset block, 3 h, 6 h or 9 h or
    more after the onset. The delays are whole blocks, so they are shown as shares, not as a smoothed density."""
    classes = [(0, "in the onset block (in time)"), (3, "3 h after onset"), (6, "6 h after onset"),
               (9, "9 h or more after onset")]
    colours = ["#c9ddf2", "#7fb0de", "#2c6db5", "#0b2f5e"]        # light = early, dark = late
    fig = go.Figure()
    for (hours, label), colour in zip(classes, colours):
        shares, counts = [], []
        for name in names:
            delays = events[f"{name} | delay_h"].dropna()
            hit = (delays >= 9) if hours == 9 else (delays == hours)
            counts.append(int(hit.sum()))
            shares.append(100 * hit.mean())
        fig.add_bar(y=list(names), x=shares, orientation="h", name=label, marker=dict(color=colour,
                    line=dict(color="white", width=1)), customdata=counts,
                    text=[f"{s:.0f}%" if s >= 6 else "" for s in shares], textposition="inside",
                    insidetextanchor="middle", textfont=dict(size=13, color="white" if hours else INK),
                    hovertemplate="<b>%{y}</b><br>" + label + ": %{customdata} events (%{x:.1f}%)<extra></extra>")
    detected = [int(events[f"{n} | detected"].sum()) for n in names]
    fig.update_layout(title="<b>When the first warning came</b> in the detected storm events (test 2021–2025)",
                      barmode="stack", height=150 + 62 * len(names), width=1100,
                      margin=dict(l=40, r=30, t=60, b=110),
                      xaxis=dict(title="share of the detected events (%)", range=[0, 100], dtick=20),
                      yaxis=dict(title=None, autorange="reversed", tickfont=dict(size=13),
                                 ticktext=[f"{n}  ({d} events)" for n, d in zip(names, detected)],
                                 tickvals=list(names)),
                      legend=dict(orientation="h", x=0, y=-0.22, yanchor="top", traceorder="normal"))
    return fig


def error_correlation(evaluation, forecasts, storms_only=False):
    """Correlation of the Kp errors of every pair of forecasts, ordered so that similar forecasts sit together."""
    part = evaluation[evaluation["storm"]] if storms_only else evaluation
    y = part["observed_kp"].to_numpy(np.float64)
    errors = pd.DataFrame({n: part[f"{k}__kp"].to_numpy(np.float64) - y for n, k in forecasts.items()})
    corr = errors.corr()
    values, vectors = np.linalg.eigh(corr.to_numpy())
    order = list(corr.index[np.argsort(vectors[:, -2])])           # second eigenvector groups the forecasts
    corr = corr.loc[order, order]
    fig = go.Figure(go.Heatmap(
        z=corr.to_numpy(), x=order, y=order, zmin=0, zmax=1, xgap=2, ygap=2,
        colorscale=[[0, "#f3f6fb"], [0.5, "#8fb3d9"], [0.8, "#2c6db5"], [1, "#0b2f5e"]],
        text=np.round(corr.to_numpy(), 2), texttemplate="%{text:.2f}",
        textfont=dict(size=12), hovertemplate="%{y}<br>%{x}<br>error correlation %{z:.3f}<extra></extra>",
        colorbar=dict(title=dict(text="error<br>correlation"), thickness=16)))
    fig.update_layout(title=f"<b>How similar the errors of the forecasts are</b> ({'storm blocks' if storms_only else 'all blocks'}, "
                            "test 2021–2025)", width=1000, height=820, margin=dict(l=40, r=30, t=60, b=40),
                      xaxis=dict(showgrid=False, tickangle=-40, tickfont=dict(size=12), side="bottom"),
                      yaxis=dict(showgrid=False, autorange="reversed", tickfont=dict(size=12)))
    return fig
