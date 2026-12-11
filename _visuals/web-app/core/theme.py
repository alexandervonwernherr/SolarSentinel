"""Colours, storm scale, the Plotly layout of every chart and the look of the site.

Chart colours: a validated colour-blind-safe set (blue, orange, aqua); magnitudes use one hue from light (low) to
dark (high). Site colours: navy, the yellow and orange of the Sun and the green, teal and violet of the aurora, used
for the page headers, section titles, cards and the SolarSentinel emblem.
"""
from __future__ import annotations

import base64

import plotly.graph_objects as go
import plotly.io as pio

INK = "#1f2430"
MUTED = "#5f6573"
GRID = "#e3e6ec"
SURFACE = "#ffffff"
GRU = "#257de0"            # GRU seed ensemble (best forecast)
LGBM = "#f47230"           # LightGBM second opinion
AQUA = "#00a886"           # third series where needed
PERSISTENCE = "#6b7080"
OBSERVED = "#2b2f3a"
WARNING = "#c62828"
WINDOW_FILL = "rgba(37, 125, 224, 0.09)"

# Kp from quiet (light) to extreme storm (dark), one hue.
KP_SCALE = [[0.0, "#fdf1e8"], [0.33, "#f8c9a8"], [0.5, "#f19a6c"], [0.62, "#e0673d"],
            [0.75, "#c0391f"], [0.88, "#8f1d12"], [1.0, "#5a0f08"]]

# thresholds at the lower third (5- = 14/3 ...), the same storm line as the forecast's warning
G_LEVELS = [(26 / 3, "G5", "extreme storm"), (23 / 3, "G4", "severe storm"), (20 / 3, "G3", "strong storm"),
            (17 / 3, "G2", "moderate storm"), (14 / 3, "G1", "minor storm"), (3.5, "", "active"),
            (2.5, "", "unsettled"), (-1.0, "", "quiet")]


def kp_colour(kp):
    """Colour of a Kp value on KP_SCALE (0-9)."""
    import plotly.colors as pc
    x = min(max(float(kp) / 9.0, 0.0), 1.0)
    return pc.sample_colorscale(KP_SCALE, [x])[0]


def g_class(kp):
    """NOAA G-scale class and words for a Kp value (storm from Kp >= 5-, i.e. 4.667)."""
    for threshold, g, words in G_LEVELS:
        if kp >= threshold:
            return g, words
    return "", "quiet"


def kp_label(kp):
    """Kp as the official thirds, e.g. 4.667 -> '5-'."""
    thirds = int(round(float(kp) * 3))
    whole, rest = divmod(thirds, 3)
    return {0: f"{whole}o", 1: f"{whole}+", 2: f"{whole + 1}-"}[rest]


def register_template():
    axis = dict(showgrid=True, gridcolor=GRID, gridwidth=1, zeroline=False, linecolor="#8a8f9c", linewidth=1.2,
                showline=True, ticks="outside", tickcolor="#8a8f9c", ticklen=5,
                tickfont=dict(size=13, color=INK), title=dict(font=dict(size=14, color=INK)), automargin=True)
    template = go.layout.Template()
    template.layout = go.Layout(
        font=dict(family="Inter, Segoe UI, Helvetica, Arial, sans-serif", size=14, color=INK),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor=SURFACE,
        colorway=[GRU, LGBM, AQUA, PERSISTENCE],
        margin=dict(l=70, r=28, t=56, b=110),
        xaxis=axis, yaxis=axis,
        legend=dict(orientation="h", yanchor="top", y=-0.3, xanchor="left", x=0, font=dict(size=13, color=INK),
                    bgcolor="rgba(0,0,0,0)"),
        hoverlabel=dict(bgcolor="white", bordercolor="#8a8f9c", font=dict(color=INK, size=13)),
        title=dict(font=dict(size=17, color=INK), x=0, xanchor="left"),
    )
    pio.templates["solarsentinel"] = template
    pio.templates.default = "solarsentinel"


register_template()

# Brand colours of the site: navy of the night sky, the yellow and orange of the Sun, the green, teal and violet
# of the aurora. Used for headers, section bars and cards; the charts keep their validated colours above.
NAVY = "#1d3461"
NAVY_LIGHT = "#2f5597"
SUN = "#f6b70f"
SUN_DEEP = "#f2831f"
AURORA_GREEN = "#23b37a"
AURORA_TEAL = "#139fb8"
AURORA_VIOLET = "#7a5cc2"
SPECTRUM = f"linear-gradient(90deg,{SUN},{SUN_DEEP},#e2557b,{AURORA_VIOLET},{AURORA_TEAL},{AURORA_GREEN})"

# The SolarSentinel emblem (drawn for this project): the Sun with its corona, magnetic field loops reaching out,
# and the Earth with an aurora ring.
LOGO_SVG = f"""<svg viewBox="0 0 120 120" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="SolarSentinel">
<defs>
 <radialGradient id="ss-sun" cx="42%" cy="40%" r="62%"><stop offset="0" stop-color="#fff6c8"/>
  <stop offset=".45" stop-color="{SUN}"/><stop offset="1" stop-color="{SUN_DEEP}"/></radialGradient>
 <radialGradient id="ss-glow" r="50%"><stop offset=".55" stop-color="{SUN}" stop-opacity=".55"/>
  <stop offset="1" stop-color="{SUN}" stop-opacity="0"/></radialGradient>
 <radialGradient id="ss-earth" cx="38%" cy="35%" r="70%"><stop offset="0" stop-color="#8fd3ff"/>
  <stop offset=".6" stop-color="#2f7fd1"/><stop offset="1" stop-color="#173f7a"/></radialGradient>
 <linearGradient id="ss-aurora" x1="0" x2="1"><stop offset="0" stop-color="{AURORA_GREEN}"/>
  <stop offset=".5" stop-color="{AURORA_TEAL}"/><stop offset="1" stop-color="{AURORA_VIOLET}"/></linearGradient>
</defs>
<circle cx="46" cy="58" r="44" fill="url(#ss-glow)"/>
<circle cx="46" cy="58" r="29" fill="url(#ss-sun)"/>
<g fill="none" stroke="#ffffff" stroke-opacity=".85" stroke-width="2.4" stroke-linecap="round">
 <path d="M58 40 C 80 18, 104 36, 96 58"/><path d="M60 50 C 78 38, 92 48, 90 60"/>
 <path d="M60 76 C 80 98, 104 82, 96 62" stroke-opacity=".6"/></g>
<circle cx="96" cy="60" r="11" fill="url(#ss-earth)" stroke="#ffffff" stroke-width="1.5"/>
<path d="M88 51 a 11 5 -18 0 1 17 -2" fill="none" stroke="url(#ss-aurora)" stroke-width="3" stroke-linecap="round"/>
</svg>"""

CSS = f"""
<style>
.block-container {{padding: 4.6rem 2.6rem 3rem 2.6rem; max-width: 100%;}}
[data-testid="stElementContainer"]:has([data-testid="stPlotlyChart"]) {{align-self: center;}}
[data-testid="stPageLink"] a {{border: 1px solid #e3e8f2; border-radius: 12px; padding: 10px 14px; background: white;
  box-shadow: 0 3px 10px rgba(29,52,97,.06);}}
[data-testid="stPageLink"] p {{font-size: 1.02rem; font-weight: 650; color: {NAVY};}}
[data-testid="stTopNav"] {{gap: 4px;}}
[data-testid="stTopNavLink"] {{padding: 8px 14px !important; border-radius: 10px;}}
[data-testid="stTopNavLink"] p, [data-testid="stTopNavLink"] span {{font-size: 1.04rem !important; font-weight: 600;
  color: {NAVY} !important;}}
[data-testid="stTopNavLink"]:hover {{background: #eef2fa;}}
[data-testid="stTopNavLink"][aria-current="page"], [data-testid="stTopNavLink"][aria-selected="true"] {{
  background: {NAVY}; }}
[data-testid="stTopNavLink"][aria-current="page"] p, [data-testid="stTopNavLink"][aria-current="page"] span,
[data-testid="stTopNavLink"][aria-selected="true"] p, [data-testid="stTopNavLink"][aria-selected="true"] span {{
  color: white !important;}}
[data-testid="stHeader"] {{border-bottom: 3px solid transparent; border-image: {SPECTRUM} 1;}}
[data-testid="stTab"] {{padding: 6px 14px !important; border-radius: 10px 10px 0 0;}}
[data-testid="stTab"] p {{font-size: 1.06rem !important; font-weight: 650; color: {NAVY};}}
[data-testid="stTab"][aria-selected="true"] {{background: #eaf1fc;}}
.ss-sun {{display: flex; gap: 12px; margin-top: 14px;}}
.ss-sun figure {{flex: 1 1 0; margin: 0; background: #0b1020; border-radius: 14px; padding: 8px; text-align: center;
  box-shadow: 0 6px 18px rgba(29,52,97,.18);}}
.ss-sun img {{width: 100%; border-radius: 50%; display: block;}}
.ss-sun figcaption {{color: #dfe6f5; font-size: .8rem; margin-top: 6px; line-height: 1.3;}}
.ss-header {{display: flex; align-items: center; gap: 22px; border-radius: 18px; padding: 22px 28px 24px 26px;
  margin: 0 0 18px 0; color: white; position: relative; overflow: hidden;
  background: radial-gradient(circle at 96% 8%, rgba(19,159,184,.55), rgba(19,159,184,0) 30%),
              radial-gradient(circle at 70% 130%, rgba(122,92,194,.45), rgba(122,92,194,0) 40%),
              linear-gradient(115deg, {NAVY} 0%, {NAVY_LIGHT} 60%, #3f7ccc 100%);}}
.ss-header::after {{content: ""; position: absolute; left: 0; right: 0; bottom: 0; height: 6px; background: {SPECTRUM};}}
.ss-header .logo {{width: 84px; height: 84px; flex: 0 0 84px;}}
.ss-header .eyebrow {{text-transform: uppercase; letter-spacing: .14em; font-size: .78rem; font-weight: 700;
  color: {SUN};}}
.ss-header h1 {{margin: 2px 0 6px 0; padding: 0; font-size: 2.35rem; line-height: 1.12; color: white; font-weight: 800;}}
.ss-header p {{margin: 0; font-size: 1.0rem; line-height: 1.45; color: rgba(255,255,255,.9); max-width: 1150px;}}
.ss-section {{display: flex; gap: 14px; align-items: stretch; margin: 30px 0 10px 0;}}
.ss-section .bar {{width: 7px; border-radius: 4px; flex: 0 0 7px;
  background: linear-gradient(180deg, {SUN}, {SUN_DEEP} 35%, {AURORA_VIOLET} 70%, {AURORA_TEAL});}}
.ss-section h3 {{margin: 0; padding: 0; font-size: 1.55rem; font-weight: 750; color: {NAVY}; line-height: 1.25;}}
.ss-section p {{margin: 4px 0 0 0; font-size: .95rem; color: #4d5566; line-height: 1.45;}}
.ss-hero {{border-radius: 16px; padding: 20px 24px; color: white; margin-bottom: 6px;
  box-shadow: 0 8px 22px rgba(29,52,97,.18);}}
.ss-hero h2 {{margin: 0; font-size: 2.7rem; line-height: 1.1; color: white;}}
.ss-hero .sub {{opacity: .93; font-size: .98rem; margin-top: 4px;}}
.ss-pill {{display: inline-block; padding: 2px 10px; border-radius: 999px; font-size: .8rem; font-weight: 600;
  margin-right: 6px; border: 1px solid rgba(0,0,0,.08);}}
.ss-note {{color: #5f6573; font-size: .86rem;}}
.ss-kpi {{border: 1px solid #e3e8f2; border-top: 4px solid {AURORA_TEAL}; border-radius: 14px; padding: 14px 18px;
  background: white; height: 100%; box-shadow: 0 4px 14px rgba(29,52,97,.07);}}
.ss-kpi .v {{font-size: 1.8rem; font-weight: 800; color: {NAVY};}}
.ss-kpi .l {{font-size: .85rem; color: #4d5566;}}
.ss-minirow {{display: flex; gap: 10px; flex-wrap: wrap; margin: 6px 0 4px 0;}}
.ss-mini {{flex: 1 1 110px; border: 1px solid #e3e8f2; border-radius: 12px; padding: 9px 13px; background: #f8faff;}}
.ss-mini .v {{font-size: 1.4rem; font-weight: 800; color: {NAVY}; white-space: nowrap;}}
.ss-mini .l {{font-size: .8rem; font-weight: 650; color: #1f2430;}}
.ss-mini .n {{font-size: .74rem; color: #5f6573;}}
.ss-cards {{display: grid; grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap: 16px; margin: 6px 0;}}
.ss-card {{background: white; border: 1px solid #e3e8f2; border-radius: 16px; padding: 18px 20px;
  box-shadow: 0 4px 16px rgba(29,52,97,.07); position: relative; overflow: hidden;}}
.ss-card::before {{content: ""; position: absolute; left: 0; top: 0; right: 0; height: 5px; background: var(--accent);}}
.ss-card .icon {{font-size: 1.9rem; line-height: 1;}}
.ss-card h4 {{margin: 10px 0 6px 0; padding: 0; font-size: 1.12rem; font-weight: 750; color: {NAVY};}}
.ss-card p {{margin: 0; font-size: .93rem; color: #3f4757; line-height: 1.5;}}
.ss-card .big {{font-size: 2.1rem; font-weight: 800; color: {NAVY}; margin-top: 6px;}}
.ss-person {{text-align: center; padding: 24px 18px;}}
.ss-person .avatar {{width: 92px; height: 92px; border-radius: 50%; margin: 0 auto 12px auto; display: flex;
  align-items: center; justify-content: center; font-size: 2rem; font-weight: 800; color: white;
  background: var(--accent); box-shadow: 0 0 0 5px white, 0 0 0 8px var(--ring);}}
.ss-person h4 {{margin-top: 4px; font-size: 1.2rem;}}
.ss-steps {{display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 0; margin: 8px 0;}}
.ss-step {{padding: 16px 18px 16px 18px; border-left: 3px solid #e3e8f2; position: relative;}}
.ss-step .n {{width: 34px; height: 34px; border-radius: 50%; background: var(--accent); color: white; font-weight: 800;
  display: flex; align-items: center; justify-content: center; margin-bottom: 8px;}}
.ss-step h4 {{margin: 0 0 4px 0; padding: 0; font-size: 1.02rem; font-weight: 750; color: {NAVY};}}
.ss-step p {{margin: 0; font-size: .88rem; color: #3f4757; line-height: 1.45;}}
</style>
"""


def logo_img(size):
    """The emblem as an image tag (an inline SVG would be removed by the HTML sanitizer of st.html)."""
    data = base64.b64encode(LOGO_SVG.encode("utf-8")).decode("ascii")
    return f'<img src="data:image/svg+xml;base64,{data}" width="{size}" height="{size}" alt="SolarSentinel emblem">'


def page_header(title, subtitle, eyebrow="SolarSentinel · geomagnetic storm forecast"):
    """The coloured header band at the top of every page, with the emblem, title and a short description."""
    return (f'<div class="ss-header"><div class="logo">{logo_img(84)}</div><div>'
            f'<div class="eyebrow">{eyebrow}</div><h1>{title}</h1><p>{subtitle}</p></div></div>')


def section_header(title, caption=None):
    """A section title with the Sun-to-aurora bar on its left."""
    note = f"<p>{caption}</p>" if caption else ""
    return f'<div class="ss-section"><div class="bar"></div><div><h3>{title}</h3>{note}</div></div>'


def cards(items):
    """Cards in a responsive grid: [(icon, title, text, accent colour), ...] as HTML."""
    cells = "".join(f'<div class="ss-card" style="--accent:{accent}"><div class="icon">{icon}</div><h4>{title}</h4>'
                    f'<p>{text}</p></div>' for icon, title, text, accent in items)
    return f'<div class="ss-cards">{cells}</div>'


def mini_kpis(items):
    """A row of small value tiles: [(value, label, note), ...] as HTML."""
    cells = "".join(f'<div class="ss-mini"><div class="v">{v}</div><div class="l">{label}</div>'
                    f'<div class="n">{note}</div></div>' for v, label, note in items)
    return f'<div class="ss-minirow">{cells}</div>'


# What each level means for infrastructure, in our own words after the NOAA SWPC space weather scales
# (https://www.swpc.noaa.gov/noaa-scales-explanation). Aurora latitudes are geomagnetic and approximate.
IMPACTS = [
    ("", "quiet to active", "Kp below 5−", "No notable effects on power grids, satellites or navigation."),
    ("G1", "minor storm", "Kp 5", "Weak fluctuations in power grids; small effects on satellite operations; "
                                  "aurora at high latitudes (northern Scandinavia)."),
    ("G2", "moderate storm", "Kp 6", "Voltage alarms possible in high-latitude grids; more drag on low satellites; "
                                     "HF radio fades near the poles; aurora down to about 55° latitude."),
    ("G3", "strong storm", "Kp 7", "Grid voltage corrections may be needed; satellite surface charging; "
                                   "intermittent GNSS and HF problems; aurora down to about 50° (northern Germany)."),
    ("G4", "severe storm", "Kp 8", "Widespread voltage control problems; satellite tracking problems; GNSS "
                                   "degraded for hours; aurora down to about 45° (southern Germany, the Alps)."),
    ("G5", "extreme storm", "Kp 9", "Possible grid collapse and transformer damage; extensive satellite problems; "
                                    "HF radio out for days; aurora down to about 40°."),
]


def impact_ladder(kp):
    """The G scale as a list, the level of the forecast highlighted, with what it means."""
    g, _ = g_class(kp)
    rows = []
    for level, words, kp_text, text in reversed(IMPACTS):
        active = level == g
        style = (f"background:{kp_colour(max(kp, 0.5))};color:{'white' if kp >= 4.5 else INK};font-weight:600;"
                 if active else "color:#5f6573;")
        rows.append(f'<div style="display:flex;gap:10px;padding:5px 10px;border-radius:8px;{style}">'
                    f'<div style="width:34px">{level or "–"}</div><div style="width:120px">{words}</div>'
                    f'<div style="white-space:nowrap">{kp_text}</div></div>')
    current = next(text for level, _, _, text in IMPACTS if level == g)
    return ('<div style="border:1px solid #e6e8ee;border-radius:12px;padding:10px 12px;font-size:.85rem">'
            '<div style="font-weight:600;margin-bottom:4px">What this level means</div>'
            + "".join(rows) + f'<div style="margin-top:8px;color:#1f2430">{current}</div>'
            '<div style="margin-top:4px;color:#8a8f9c;font-size:.75rem">After the NOAA SWPC space weather scales.</div>'
            '</div>')
