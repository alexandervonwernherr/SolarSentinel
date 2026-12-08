"""Aurora and impact map: how far toward the equator the aurora can be seen for a forecast Kp.

Geomagnetic latitude: centred dipole of the World Magnetic Model 2025 (geomagnetic north pole at
80.79 N geocentric, 72.76 W; NOAA NCEI). Equatorward limit where the aurora can be seen, after
the NOAA SWPC geomagnetic storm scale: Kp 6 (G2) 55, Kp 7 (G3) 50, Kp 8 (G4) 45, Kp 9 (G5) 40 degrees
geomagnetic latitude; Kp 5 (G1) 60 degrees continues the same 5-degree step; at quiet times the
aurora lies near 67 degrees (NOAA NWS training material). Between these points the limit is
interpolated linearly. The limit is approximate: it describes the aurora low on the northern
horizon in a dark, clear sky near local midnight.

Chance of seeing the aurora at a place: the probability that the observed Kp reaches the Kp the
place needs, from the 10%, 50% and 90% quantiles of the forecast (distribution function linear
between the quantiles, continued with the slope of the nearest segment, limited to 0-1).
Darkness: the sun must be at least 12 degrees below the horizon (end of nautical twilight) at the
middle of the target block; solar position after the low-precision formulas of the Astronomical
Almanac (accuracy about 0.01 degrees).
Infrastructure: the effects of the forecast G level (NOAA SWPC scale, qualitative) are strongest
inside the aurora limit; they are listed next to the map, not computed for single places.
"""
from __future__ import annotations

import numpy as np
import plotly.colors as pc
import plotly.graph_objects as go

from . import theme

POLE_LAT, POLE_LON = 80.79, -72.76            # WMM2025 geomagnetic north pole, geocentric (degrees)
KP_POINTS = np.array([0.0, 5.0, 6.0, 7.0, 8.0, 9.0])
LAT_POINTS = np.array([67.0, 60.0, 55.0, 50.0, 45.0, 40.0])
AURORA = "#00a886"
DARK_SUN_ELEVATION = -12.0                    # degrees: sky dark enough for the aurora
CHANCE_SCALE = [[0.0, "#eaf7f3"], [0.25, "#b3e4d5"], [0.5, "#62c6a8"], [0.75, "#1f9e7e"], [1.0, "#00785d"]]
DAYLIGHT = "rgba(96, 102, 116, 0.30)"
# city: (latitude, longitude, label position on the map)
CITIES = {"Tromsø": (69.65, 18.96, "bottom right"), "Reykjavík": (64.15, -21.94, "middle left"),
          "Helsinki": (60.17, 24.94, "middle right"), "Oslo": (59.91, 10.75, "top center"),
          "Stockholm": (59.33, 18.07, "bottom right"), "Edinburgh": (55.95, -3.19, "middle left"),
          "Copenhagen": (55.68, 12.57, "top right"), "Hamburg": (53.55, 9.99, "top left"),
          "Berlin": (52.52, 13.40, "middle right"), "London": (51.51, -0.13, "middle left"),
          "Weimar": (50.98, 11.33, "bottom left"), "Paris": (48.86, 2.35, "middle left"),
          "Munich": (48.14, 11.58, "bottom center"), "Vienna": (48.21, 16.37, "middle right"),
          "Rome": (41.90, 12.50, "middle right"), "Madrid": (40.42, -3.70, "middle left"),
          "Anchorage": (61.22, -149.90, "middle right"), "Seattle": (47.61, -122.33, "bottom right"),
          "Toronto": (43.65, -79.38, "top center"), "Chicago": (41.88, -87.63, "middle left"),
          "New York": (40.71, -74.01, "middle right")}
VIEWS = {"Europe": dict(center=(55.0, 8.0), scale=2.3, label_lon=-13.0),
         "North America": dict(center=(52.0, -100.0), scale=1.9, label_lon=-134.0)}


def _unit(lat, lon):
    lat, lon = np.radians(lat), np.radians(lon)
    return np.stack([np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)], axis=-1)


def geomagnetic_latitude(lat, lon):
    """Dipole geomagnetic latitude (degrees) of geographic points."""
    pole = _unit(POLE_LAT, POLE_LON)
    return np.degrees(np.arcsin(np.clip(_unit(np.asarray(lat, float), np.asarray(lon, float)) @ pole, -1, 1)))


def geomagnetic_circle(mag_lat, n=361):
    """Geographic latitude and longitude of the circle of constant geomagnetic latitude."""
    z = _unit(POLE_LAT, POLE_LON)
    y = np.cross([0.0, 0.0, 1.0], z)
    y /= np.linalg.norm(y)
    x = np.cross(y, z)
    mag_lon = np.radians(np.linspace(0.0, 360.0, n))
    m = np.radians(mag_lat)
    v = (np.cos(m) * np.cos(mag_lon))[:, None] * x + (np.cos(m) * np.sin(mag_lon))[:, None] * y + np.sin(m) * z
    return np.degrees(np.arcsin(v[:, 2])), np.degrees(np.arctan2(v[:, 1], v[:, 0]))


def boundary_latitude(kp):
    """Equatorward geomagnetic latitude where the aurora can be seen for a Kp value (0-9)."""
    return np.interp(np.clip(np.asarray(kp, dtype=float), 0.0, 9.0), KP_POINTS, LAT_POINTS)


def kp_needed(mag_lat):
    """Lowest Kp at which the aurora can be seen at a geomagnetic latitude (inf below 40 degrees)."""
    mag_lat = np.asarray(mag_lat, dtype=float)
    kp = np.interp(-mag_lat, -LAT_POINTS, KP_POINTS)
    return np.where(mag_lat < LAT_POINTS[-1], np.inf, np.where(mag_lat >= LAT_POINTS[0], 0.0, kp))


def chance(kp_need, q10, q50, q90):
    """Probability that the observed Kp reaches kp_need, from three forecast quantiles."""
    need = np.asarray(kp_need, dtype=float)
    q10, q50 = min(q10, q50), q50
    q90 = max(q90, q50)
    low_slope = 0.4 / max(q50 - q10, 1e-6)
    high_slope = 0.4 / max(q90 - q50, 1e-6)
    cdf = np.where(need <= q10, 0.1 - low_slope * (q10 - need),
                   np.where(need <= q50, 0.1 + low_slope * (need - q10),
                            np.where(need <= q90, 0.5 + high_slope * (need - q50), 0.9 + high_slope * (need - q90))))
    return np.where(np.isfinite(need), 1.0 - np.clip(cdf, 0.0, 1.0), 0.0)


def subsolar_point(when):
    """Geographic latitude and longitude where the sun is overhead at a UTC time (degrees)."""
    import pandas as pd
    t = pd.Timestamp(when)
    t = t.tz_localize("UTC") if t.tzinfo is None else t.tz_convert("UTC")
    n = (t - pd.Timestamp("2000-01-01 12:00", tz="UTC")).total_seconds() / 86400.0
    mean_longitude = np.radians((280.460 + 0.9856474 * n) % 360)
    anomaly = np.radians((357.528 + 0.9856003 * n) % 360)
    ecliptic = mean_longitude + np.radians(1.915) * np.sin(anomaly) + np.radians(0.020) * np.sin(2 * anomaly)
    obliquity = np.radians(23.439 - 0.0000004 * n)
    declination = np.arcsin(np.sin(obliquity) * np.sin(ecliptic))
    right_ascension = np.arctan2(np.cos(obliquity) * np.sin(ecliptic), np.cos(ecliptic))
    sidereal = np.radians((280.46061837 + 360.98564736629 * n) % 360)
    lon = (np.degrees(right_ascension - sidereal) + 180) % 360 - 180
    return float(np.degrees(declination)), float(lon)


def sun_elevation(lat, lon, when):
    """Elevation of the sun above the horizon (degrees) at geographic points and a UTC time."""
    sun = _unit(*subsolar_point(when))
    return np.degrees(np.arcsin(np.clip(_unit(np.asarray(lat, float), np.asarray(lon, float)) @ sun, -1, 1)))


def small_circle(center_lat, center_lon, radius_deg, n=361):
    """Points at a fixed angular distance from a centre (degrees), e.g. the edge of darkness."""
    z = _unit(center_lat, center_lon)
    helper = np.array([0.0, 0.0, 1.0]) if abs(center_lat) < 89 else np.array([1.0, 0.0, 0.0])
    y = np.cross(helper, z)
    y /= np.linalg.norm(y)
    x = np.cross(y, z)
    a = np.radians(np.linspace(0.0, 360.0, n))
    r = np.radians(radius_deg)
    v = (np.sin(r) * np.cos(a))[:, None] * x + (np.sin(r) * np.sin(a))[:, None] * y + np.cos(r) * z
    return np.degrees(np.arcsin(np.clip(v[:, 2], -1, 1))), np.degrees(np.arctan2(v[:, 1], v[:, 0]))


def city_table(kp, lo, hi, quantiles=None, when=None):
    """Every city with its geomagnetic latitude, the Kp it needs, the outlook, and (if the forecast
    quantiles and the time are given) its chance of seeing the aurora and whether the sky is dark."""
    import pandas as pd
    names = list(CITIES)
    lat, lon = np.array([CITIES[c][:2] for c in names]).T
    mag = geomagnetic_latitude(lat, lon)
    need = kp_needed(mag)
    status = np.where(need <= lo, "likely", np.where(need <= kp, "possible", np.where(need <= hi, "only if the storm "
                                                                                       "is at the upper end",
                                                                                       "not expected")))
    table = pd.DataFrame({"city": names, "latitude": lat, "longitude": lon, "geomagnetic latitude": mag,
                          "Kp needed": need, "aurora": status})
    if quantiles is not None:
        table["chance (%)"] = 100 * chance(need, *quantiles)
    if when is not None:
        table["sun elevation"] = sun_elevation(lat, lon, when)
        table["dark sky"] = table["sun elevation"] < DARK_SUN_ELEVATION
    return table.sort_values("geomagnetic latitude", ascending=False).reset_index(drop=True)


def _label_point(lat, lon, label_lon):
    """The point of a circle on the southern side nearest to a longitude (for its label)."""
    near = np.abs(((lon - label_lon + 180) % 360) - 180) < 4
    i = np.flatnonzero(near)[np.argmin(lat[near])] if near.any() else int(np.argmin(lat))
    return lat[i], lon[i]


def _band_path(lat_a, lon_a, lat_b, lon_b, step=30):
    """Closed sectors between two concentric circles (inner circle forward, outer backward), separated by
    None: a ring split into pieces that the map fills on the correct side."""
    lat, lon = [], []
    for start in range(0, len(lat_a) - 1, step):
        i = np.arange(start, min(start + step, len(lat_a) - 1) + 1)
        lat += list(lat_a[i]) + list(lat_b[i][::-1]) + [lat_a[i[0]], None]
        lon += list(lon_a[i]) + list(lon_b[i][::-1]) + [lon_a[i[0]], None]
    return lat, lon


def impacts_text(kp):
    """What the forecast G level means for infrastructure (NOAA SWPC scale, in our own words)."""
    g, words = theme.g_class(kp)
    text = next(t for level, _, _, t in theme.IMPACTS if level == g)
    return f"{g + ' ' if g else ''}{words}: {text}"


def aurora_map(kp, lo, hi, quantiles, when, view="Europe", title=None):
    """Orthographic map: chance of seeing the aurora (colour), daylight and twilight (grey), the aurora
    limit of the forecast and of its 80% interval, the G-scale limits, and the cities with their chance."""
    import pandas as pd
    setting = VIEWS[view]
    when = pd.Timestamp(when)
    figure = go.Figure()
    # chance of seeing the aurora: bands of 1 degree geomagnetic latitude, coloured at their middle
    for top in np.arange(90.0, 30.0, -1.0):
        p = float(chance(kp_needed(top - 0.5), *quantiles))
        if p < 0.02:
            continue
        lat_a, lon_a = geomagnetic_circle(top)
        lat_b, lon_b = geomagnetic_circle(top - 1.0)
        lat, lon = _band_path(lat_a, lon_a, lat_b, lon_b)
        colour = pc.sample_colorscale(CHANCE_SCALE, [p])[0]
        figure.add_trace(go.Scattergeo(lat=lat, lon=lon, mode="lines", fill="toself", fillcolor=colour,
                                       line=dict(width=0.5, color=colour), opacity=0.5, hoverinfo="skip",
                                       showlegend=False))
    figure.add_trace(go.Scattergeo(
        lat=[0.0], lon=[0.0], mode="markers", hoverinfo="skip", showlegend=False,
        marker=dict(size=0.1, opacity=0, color=[0.0], cmin=0, cmax=100, colorscale=CHANCE_SCALE,
                    colorbar=dict(title=dict(text="chance of<br>seeing the<br>aurora", side="top"), thickness=14,
                                  len=0.36, x=0.74, xanchor="left", y=0.02, yanchor="bottom", ticksuffix="%"))))
    # daylight and twilight: rings around the point where the sun is overhead, out to 102 degrees
    sun_lat, sun_lon = subsolar_point(when)
    edges = np.linspace(0.5, 90.0 - DARK_SUN_ELEVATION, 18)
    lat, lon = [], []
    for r_a, r_b in zip(edges[:-1], edges[1:]):
        part = _band_path(*small_circle(sun_lat, sun_lon, r_a), *small_circle(sun_lat, sun_lon, r_b))
        lat += part[0]
        lon += part[1]
    figure.add_trace(go.Scattergeo(lat=lat, lon=lon, mode="lines", fill="toself", fillcolor=DAYLIGHT,
                                   line=dict(width=0), hoverinfo="skip", name="daylight or twilight: sky not dark enough"))
    t_lat, t_lon = small_circle(sun_lat, sun_lon, 90.0 - DARK_SUN_ELEVATION)
    figure.add_trace(go.Scattergeo(lat=t_lat, lon=t_lon, mode="lines", line=dict(color="#4b5060", width=1.6),
                                   name="edge of darkness (sun 12° below the horizon)", hoverinfo="skip"))
    for k, (level, *_rest) in zip((5, 6, 7, 8, 9), theme.IMPACTS[1:]):
        c_lat, c_lon = geomagnetic_circle(float(boundary_latitude(k)))
        figure.add_trace(go.Scattergeo(lat=c_lat, lon=c_lon, mode="lines", hoverinfo="skip", showlegend=False,
                                       line=dict(color="#8a8f9c", width=1.2, dash="dot")))
        y, x = _label_point(c_lat, c_lon, setting["label_lon"])
        figure.add_trace(go.Scattergeo(lat=[y], lon=[x], mode="text", text=[f"{level} (Kp {k})"],
                                       textfont=dict(size=12, color="#3b4050"), textposition="top center",
                                       hoverinfo="skip", showlegend=False))
    for value, end in ((lo, "lower"), (hi, "upper")):
        c_lat, c_lon = geomagnetic_circle(float(boundary_latitude(value)))
        figure.add_trace(go.Scattergeo(lat=c_lat, lon=c_lon, mode="lines", line=dict(color="#00664f", width=2, dash="dash"),
                                       name=f"{end} end of the 80% interval (Kp {value:.2f})", hoverinfo="skip"))
    c_lat, c_lon = geomagnetic_circle(float(boundary_latitude(kp)))
    figure.add_trace(go.Scattergeo(lat=c_lat, lon=c_lon, mode="lines", line=dict(color="#003d2e", width=4),
                                   name=f"aurora limit for the forecast Kp {kp:.2f} "
                                        f"({float(boundary_latitude(kp)):.0f}° geomagnetic)", hoverinfo="skip"))
    cities = city_table(kp, lo, hi, quantiles, when)
    labels = [f"{c} {p:.0f}%" for c, p in zip(cities["city"], cities["chance (%)"])]
    figure.add_trace(go.Scattergeo(
        lat=cities["latitude"], lon=cities["longitude"], mode="markers+text", text=labels,
        textposition=[CITIES[c][2] for c in cities["city"]], textfont=dict(size=13, color=theme.INK),
        marker=dict(size=10, color="white", line=dict(color=theme.INK, width=1.6)), name="city: chance of seeing the aurora",
        customdata=np.column_stack([cities["geomagnetic latitude"], cities["Kp needed"], cities["sun elevation"]]),
        hovertemplate="%{text} chance<br>geomagnetic latitude %{customdata[0]:.1f}°, aurora from Kp %{customdata[1]:.1f}"
                      "<br>sun %{customdata[2]:.0f}° above the horizon<extra></extra>"))
    figure.update_geos(projection_type="orthographic", projection_scale=setting["scale"],
                       projection_rotation=dict(lat=setting["center"][0], lon=setting["center"][1]),
                       center=dict(lat=setting["center"][0], lon=setting["center"][1]),
                       showland=True, landcolor="#f1f2ee", showocean=True, oceancolor="#fafbfd",
                       showcountries=True, countrycolor="#8e94a0", countrywidth=0.7, coastlinecolor="#5f6573",
                       coastlinewidth=1.0, showlakes=False, lataxis=dict(showgrid=True, gridcolor="#dde1e8", dtick=10),
                       lonaxis=dict(showgrid=True, gridcolor="#dde1e8", dtick=10), domain=dict(x=[0.0, 0.72], y=[0.0, 1.0]))
    figure.update_layout(
        title=title or (f"<b>Where the aurora may be seen</b> for the forecast Kp {kp:.2f}, "
                        f"{when:%d %b %Y %H:%M} UTC ({view})"),
        width=1150, height=780, margin=dict(l=10, r=10, t=60, b=10),
        legend=dict(orientation="v", x=0.74, xanchor="left", y=0.99, yanchor="top", font=dict(size=12)))
    figure.add_annotation(text="<b>Infrastructure inside the aurora limit</b><br>(NOAA G scale, qualitative):<br>"
                               + _wrap(impacts_text(kp), 52)
                               + "<br><br>Dotted: limits of the NOAA G scale. Approximate limit for an<br>aurora low on "
                                 "the northern horizon in a clear sky.",
                          xref="paper", yref="paper", x=0.74, xanchor="left", y=0.69, yanchor="top", showarrow=False,
                          align="left", font=dict(size=12, color=theme.INK))
    return figure


def _wrap(text, width):
    lines, line = [], ""
    for word in text.split():
        if len(line) + len(word) + 1 > width:
            lines.append(line)
            line = word
        else:
            line = f"{line} {word}".strip()
    return "<br>".join(lines + [line])


def city_outlook(kp, lo, hi, quantiles=None, title=None):
    """For each city, the Kp from which the aurora can be seen (dot, coloured on the Kp scale with a
    colour bar), against the forecast (line) and its 80% interval (band)."""
    cities = city_table(kp, lo, hi, quantiles)
    cities = cities[np.isfinite(cities["Kp needed"])].iloc[::-1]
    names = list(cities["city"])
    chances = cities["chance (%)"] if quantiles is not None else np.full(len(cities), np.nan)
    figure = go.Figure()
    figure.add_vrect(x0=lo, x1=hi, fillcolor="rgba(0, 168, 134, 0.16)", line_width=0, layer="below")
    figure.add_vline(x=kp, line=dict(color="#00664f", width=3))
    # legend entries for the band and the line (shapes have none)
    figure.add_trace(go.Scatter(x=[None], y=[names[0]], mode="lines", line=dict(color="rgba(0, 168, 134, 0.35)", width=12),
                                name=f"80% interval of the forecast (Kp {lo:.2f} to {hi:.2f})"))
    figure.add_trace(go.Scatter(x=[None], y=[names[0]], mode="lines", line=dict(color="#00664f", width=3),
                                name=f"forecast Kp {kp:.2f}"))
    ticks = list(range(10))
    tick_text = [str(k) if k < 5 else f"{k} ({theme.g_class(k)[0]})" for k in ticks]
    figure.add_trace(go.Scatter(
        x=cities["Kp needed"], y=names, mode="markers", name="Kp a city needs to see the aurora",
        marker=dict(size=14, color=cities["Kp needed"], colorscale=theme.KP_SCALE, cmin=0, cmax=9,
                    line=dict(color=theme.INK, width=1.2),
                    colorbar=dict(title=dict(text="Kp a city<br>needs", side="top"), tickvals=ticks, ticktext=tick_text,
                                  thickness=14, len=0.75, y=0.5, x=1.02)),
        customdata=np.column_stack([cities["geomagnetic latitude"], cities["aurora"], chances]),
        hovertemplate="%{y}: aurora from Kp %{x:.1f} (geomagnetic latitude %{customdata[0]:.1f}°); "
                      "outlook: %{customdata[1]}; chance %{customdata[2]:.0f}%<extra></extra>"))
    figure.update_layout(
        title=title or "<b>From which Kp the aurora can be seen</b>, city by city",
        width=1050, height=250 + 26 * len(names), margin=dict(l=20, r=40, t=70, b=190),
        xaxis=dict(title="Kp", range=[-0.35, 9.35], dtick=1),
        yaxis=dict(showgrid=False, categoryorder="array", categoryarray=names, range=[-0.5, len(names) - 0.5]),
        legend=dict(orientation="h", x=0, xanchor="left", y=-64 / (26 * len(names)), yanchor="top"))
    figure.add_annotation(text="A city sees the aurora if the forecast reaches its dot: dots left of the line are "
                               "inside the forecast limit.<br>Dot colour (colour bar): "
                               "light = a weak storm is enough, dark = only a strong storm.<br>"
                               "Approximate: aurora low on the northern horizon, dark and clear sky, near local midnight.",
                          xref="paper", yref="paper", x=0, xanchor="left", y=0, yanchor="top", yshift=-108,
                          showarrow=False, align="left", font=dict(size=12, color=theme.MUTED))
    return figure
