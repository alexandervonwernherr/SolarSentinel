"""The official NOAA SWPC 3-day forecast next to our forecast.

SWPC issues a 3-day forecast at 00:30 and 12:30 UTC (and sometimes in between). Its table
"NOAA Kp index breakdown" holds one Kp value per 3-hour block for three UTC days; a storm label
such as "(G1)" may follow a value. Values were whole numbers until late 2022 and thirds (e.g.
4.67) since then. The file starts with "Issued:" or, since 2023, ":Issued:". The rules of this
parser are those used for the archived forecasts in the final comparison of the models.
"""
from __future__ import annotations

import re
from datetime import datetime

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from . import live, theme

URL = "https://services.swpc.noaa.gov/text/3-day-forecast.txt"
STORM_LINE = 14 / 3                                  # Kp 5-, NOAA G1
MONTHS = {m: i for i, m in enumerate(["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov",
                                      "Dec"], start=1)}
REGULAR_LEADS = (2.5, 5.5, 8.5, 11.5)                # hours from the regular issues to the next blocks
SWPC_COLOUR = "#9b1b30"


class SWPCFormatError(ValueError):
    """The text does not have the layout of the SWPC 3-day forecast."""


def parse_three_day(text, name="3-day forecast"):
    """The Kp table of one SWPC 3-day forecast: issued_utc, block_utc (start of the block), kp, g_label."""
    lines = text.splitlines()
    issued_match = next((m for m in (re.match(r"^:?Issued:\s*(\d{4} [A-Z][a-z]{2} \d{2} \d{4}) UTC", l.strip())
                                     for l in lines) if m), None)
    if issued_match is None:
        raise SWPCFormatError(f"{name}: no 'Issued:' line.")
    issued = pd.Timestamp(datetime.strptime(issued_match.group(1), "%Y %b %d %H%M"), tz="UTC")
    title = next((i for i, l in enumerate(lines) if l.strip().startswith("NOAA Kp index breakdown")), None)
    if title is None:
        raise SWPCFormatError(f"{name}: no Kp breakdown table.")
    end_year = int(lines[title].split()[-1])
    columns = re.findall(r"([A-Z][a-z]{2}) (\d{2})", lines[title + 2])
    if len(columns) != 3:
        raise SWPCFormatError(f"{name}: unexpected column header {lines[title + 2]!r}.")
    days = []
    for mon, day in columns:
        year = end_year - 1 if MONTHS[mon] > MONTHS[columns[-1][0]] else end_year      # table across New Year
        days.append(pd.Timestamp(year=year, month=MONTHS[mon], day=int(day), tz="UTC"))
    if abs(issued.normalize() - days[0]) > pd.Timedelta(days=1):
        raise SWPCFormatError(f"{name}: first forecast day {days[0].date()} does not fit the issue time {issued}.")
    rows = []
    for line in lines[title + 3:title + 11]:
        m = re.match(r"^(\d\d)-(\d\d)UT\s+(.*)$", line.strip())
        if m is None:
            raise SWPCFormatError(f"{name}: unexpected row {line!r}.")
        cells = re.findall(r"(\d+(?:\.\d+)?)\s*(\(G\d\))?", m.group(3))
        if len(cells) != 3:
            raise SWPCFormatError(f"{name}: row {line!r} does not hold three values.")
        for day, (value, label) in zip(days, cells):
            rows.append((issued, day + pd.Timedelta(hours=int(m.group(1))), float(value), label.strip("()")))
    table = pd.DataFrame(rows, columns=["issued_utc", "block_utc", "kp", "g_label"]).sort_values("block_utc")
    if not table["kp"].between(0, 9).all():
        raise SWPCFormatError(f"{name}: a Kp value lies outside 0-9.")
    return table.reset_index(drop=True)


def fetch_three_day(session=None):
    """The current SWPC 3-day forecast, parsed (raises live.LiveDataError if unreachable)."""
    try:
        return parse_three_day(live._get(URL, session).text, "current SWPC 3-day forecast")
    except SWPCFormatError as error:
        raise live.LiveDataError(str(error)) from error


def latest_before_block(tables):
    """For every block, the latest SWPC issue before the block starts, with its lead time and lead class
    (2.5, 5.5, 8.5 or 11.5 h; blocks with a longer lead are dropped)."""
    allrows = pd.concat(tables, ignore_index=True).drop_duplicates(["issued_utc", "block_utc"])
    allrows = allrows[allrows["issued_utc"] < allrows["block_utc"]]
    latest = allrows.sort_values("issued_utc").groupby("block_utc").tail(1).set_index("block_utc").sort_index()
    latest["lead_h"] = (latest.index - latest["issued_utc"]).dt.total_seconds() / 3600
    latest = latest[latest["lead_h"] <= 11.75].copy()
    latest["lead_class"] = np.array(REGULAR_LEADS)[np.searchsorted(REGULAR_LEADS, latest["lead_h"].to_numpy() - 0.25)]
    return latest


def comparison_figure(issue, ours=None, observed=None, now=None, title=None):
    """The three days of one SWPC issue (bars, Kp colour scale), our forecasts with their 80% interval
    (blue dots and whiskers) and, if known, the observed Kp (black line).

    issue: parsed table of one issue; ours: DataFrame with block_utc, kp, lo, hi (any blocks);
    observed: Series of observed Kp indexed by block start (UTC).
    """
    start, end = issue["block_utc"].min(), issue["block_utc"].max() + pd.Timedelta(hours=3)
    mid = issue["block_utc"] + pd.Timedelta(minutes=90)
    figure = go.Figure()
    figure.add_hrect(y0=STORM_LINE, y1=9.4, fillcolor="rgba(198, 40, 40, 0.05)", line_width=0, layer="below")
    figure.add_hline(y=STORM_LINE, line=dict(color=theme.WARNING, width=1.6, dash="dot"))
    figure.add_annotation(x=0, xref="paper", xanchor="left", y=STORM_LINE, yanchor="bottom", showarrow=False,
                          text="storm level (Kp 5−, G1)", font=dict(color=theme.WARNING, size=12))
    for day in pd.date_range(start, end, freq="1D"):
        figure.add_vline(x=day, line=dict(color="#b9bec8", width=1))
    figure.add_trace(go.Bar(
        x=mid, y=issue["kp"], width=3 * 3600e3 * 0.86,
        name=f"NOAA SWPC 3-day forecast, issued {issue['issued_utc'].iloc[0]:%d %b %H:%M} UTC",
        marker=dict(color=[theme.kp_colour(k) for k in issue["kp"]], line=dict(color=SWPC_COLOUR, width=1.6)),
        customdata=issue["g_label"],
        hovertemplate="%{x|%d %b %H:%M} UTC block: SWPC Kp %{y:.2f} %{customdata}<extra></extra>"))
    labelled = issue["g_label"] != ""
    figure.add_trace(go.Scatter(x=mid[labelled], y=np.full(labelled.sum(), 0.35), mode="text",
                                text=issue.loc[labelled, "g_label"], textfont=dict(size=12, color="white"),
                                hoverinfo="skip", showlegend=False))
    if observed is not None and len(observed):
        obs = observed[(observed.index >= start) & (observed.index < end)].sort_index()
        figure.add_trace(go.Scatter(x=obs.index + pd.Timedelta(minutes=90), y=obs.to_numpy(), mode="lines+markers",
                                    name="observed Kp", line=dict(color=theme.OBSERVED, width=2.4),
                                    marker=dict(size=7, color=theme.OBSERVED),
                                    hovertemplate="%{x|%d %b %H:%M} UTC: observed Kp %{y:.2f}<extra></extra>"))
    if ours is not None and len(ours):
        o = ours[(ours["block_utc"] >= start) & (ours["block_utc"] < end)].sort_values("block_utc")
        x = o["block_utc"] + pd.Timedelta(minutes=90)
        figure.add_trace(go.Scatter(
            x=x, y=o["kp"], mode="markers", name="our forecast (GRU ensemble, about 1 h ahead) with 80% interval",
            marker=dict(size=10, color=theme.GRU, line=dict(color="white", width=1.2)),
            error_y=dict(type="data", symmetric=False, array=o["hi"] - o["kp"], arrayminus=o["kp"] - o["lo"],
                         color=theme.GRU, thickness=2, width=4),
            hovertemplate="%{x|%d %b %H:%M} UTC: our forecast Kp %{y:.2f}<extra></extra>"))
    if now is not None:
        figure.add_vline(x=pd.Timestamp(now), line=dict(color=theme.INK, width=1.6, dash="dash"))
        figure.add_annotation(x=pd.Timestamp(now), y=9.4, yanchor="bottom", showarrow=False, text="now",
                              font=dict(size=12, color=theme.INK))
    figure.update_layout(
        title=title or "<b>Official NOAA SWPC 3-day forecast</b> next to our forecast",
        width=1150, height=520, barmode="overlay", bargap=0, margin=dict(l=20, r=30, t=70, b=120),
        xaxis=dict(title="UTC (vertical lines: midnight)", range=[start, end], tickformat="%d %b<br>%H:%M",
                   dtick=6 * 3600e3),
        yaxis=dict(title="Kp", range=[0, 9.4], dtick=1),
        legend=dict(orientation="h", x=0, xanchor="left", y=-0.27, yanchor="top"))
    return figure
