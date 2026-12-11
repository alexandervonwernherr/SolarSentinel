"""Building blocks of every page, after docs/DESIGN.md. Each returns nothing and draws into the page."""
import base64
import html
from functools import cache
from pathlib import Path

import streamlit as st

from core import theme

KIT_DIR = Path(__file__).resolve().parent
ASSETS = KIT_DIR.parent / "assets"
# No toolbar and no drag-to-zoom: on a projector a stray drag zooms a chart with no visible way back.
# Maps keep dragging (it rotates the globe); hover tooltips stay everywhere.
PLOT_CONFIG = {"displayModeBar": False, "scrollZoom": False}


def _calm(fig):
    if not any(getattr(t, "type", "") in ("scattergeo", "choropleth") for t in fig.data):
        fig.update_layout(dragmode=False)
    return fig
STORM_KP = 14 / 3            # Kp 5-, NOAA G1
DISCLAIMER = "Research prototype, not an official space weather forecast."


def inject_style():
    # no "<" or ">" may appear inside the CSS, or the HTML sanitizer drops the whole block
    st.html("<style>" + (KIT_DIR / "style.css").read_text(encoding="utf-8") + "</style>")


def status(kp):
    """'quiet', 'active' or 'storm', the same thresholds as theme.g_class."""
    return "storm" if kp >= STORM_KP - 1e-9 else "active" if kp >= 3.5 else "quiet"


def kp_text(kp):
    """Kp in the official thirds for display: 2-, 2, 2+ (the 'o' of 'whole' left out)."""
    return theme.kp_label(kp).replace("o", "")


def hero(kicker, title, lede, number=None):
    n = f' · <span class="n">{number}</span>' if number else ""
    st.html(f'<header class="ss-hero"><p class="ss-kicker">{kicker}{n}</p><h1 class="ss-title">{title}</h1>'
            f'<div class="ss-rule"></div><p class="ss-lede">{lede}</p></header>')


def h2(text):
    st.html(f'<h2 class="ss-h2">{text}</h2>')


def answer_card(label, verdict, meta, kp, kp_note, scale=True):
    """The focal card: time block, verdict, Kp in thirds big, decimal small, optional Kp scale bar."""
    s = status(kp)
    bar = ""
    if scale:
        left = max(0.0, min(kp, 9.0)) / 9 * 100
        ticks = "".join(f"<span>{i}</span>" for i in range(10))
        bar = (f'<div class="ss-scale" aria-hidden="true"><div class="ss-scale__bar">'
               f'<div class="ss-scale__mark" style="left:{left:.1f}%"></div></div>'
               f'<div class="ss-scale__ticks">{ticks}</div></div>')
    st.html(f'<section class="ss-answer is-{s}"><p class="ss-answer__label ss-kicker">{label}</p>'
            f'<div><p class="ss-answer__verdict">{verdict}</p><p class="ss-answer__meta">{meta}</p></div>'
            f'<p class="ss-answer__kp"><b>{kp_text(kp)}</b><span>{kp_note}</span></p>{bar}</section>')


def chip(text, kp=None, state=None):
    return f'<span class="ss-chip is-{state or status(kp)}">{text}</span>'


def kpis(items):
    """items: (label, value, unit, note) tuples, at most four; one HTML grid so it stays 2-up on phones."""
    tiles = "".join(f'<div class="ss-kpi"><p class="ss-kpi__label">{label}</p><p class="ss-kpi__value">{value}'
                    f'<span class="ss-kpi__unit">{unit}</span></p><p class="ss-kpi__note">{note}</p></div>'
                    for label, value, unit, note in items)
    st.html(f'<div class="ss-kpis">{tiles}</div>')


def figure(key, title, fig, takeaway, source, height=None):
    """A light panel with title, Plotly chart (its own title removed), takeaway and source line."""
    if fig is not None:
        fig.update_layout(title_text="", margin_t=min(fig.layout.margin.t or 40, 40))
        if height:
            fig.update_layout(height=height)
    with st.container(key=f"ss-fig-{key}"):
        st.html(f'<p class="ss-fig__title">{title}</p>')
        if fig is not None:
            st.plotly_chart(_calm(fig), width="stretch", config=PLOT_CONFIG, theme=None, key=f"chart-{key}")
        st.html(f'<p class="ss-fig__take"><b>Takeaway:</b> {takeaway}</p><p class="ss-fig__source">{source}</p>')


def home_link(label="Back to the live storm forecast"):
    """The way back to the start page, styled as a pill with a home icon (.st-key-ss-home in style.css)."""
    with st.container(key="ss-home"):
        st.page_link("modules/now.py", label=label, icon=":material/home:")


def figure_panel(key, title):
    """A light panel to fill yourself (for widgets or several charts); use as a context manager."""
    box = st.container(key=f"ss-fig-{key}")
    box.html(f'<p class="ss-fig__title">{title}</p>')
    return box


def aurora_layout(fig, height=640):
    """The aurora map full width with its legend below: the side panel of core.aurora does not fit a card."""
    fig.update_geos(domain=dict(x=[0.0, 1.0], y=[0.0, 1.0]))
    fig.layout.annotations = ()   # the side text on infrastructure is shown on the Now page instead
    fig.update_layout(title_text="", height=height, width=None, margin=dict(l=0, r=0, t=0, b=90),
                      legend=dict(orientation="h", x=0, xanchor="left", y=-0.02, yanchor="top", font=dict(size=15)))
    for t in fig.data:   # the one trace that carries the chance colour bar
        if t.marker is not None and t.marker.colorbar is not None and t.marker.colorbar.title.text:
            t.marker.colorbar.update(orientation="h", x=0.0, xanchor="left", y=1.0, yanchor="bottom", len=0.4,
                                     thickness=10, title=dict(text="chance of seeing the aurora", side="top"))
    return fig


def chart(fig, key):
    """A bare Plotly chart in the light template (inside figure_panel)."""
    st.plotly_chart(_calm(fig), width="stretch", config=PLOT_CONFIG, theme=None, key=f"chart-{key}")


def note(text, limit=False):
    head = "Limit:" if limit else "Why it matters:"
    st.html(f'<p class="ss-note{" is-limit" if limit else ""}"><b>{head}</b> {text}</p>')


def steps(items, now=None):
    """items: (label, title, text[, chip_html]) tuples; `now` = index of the highlighted step."""
    lis = []
    for i, item in enumerate(items):
        label, title, text, *extra = item
        badge = f" {extra[0]}" if extra else ""
        lis.append(f'<li class="ss-step{" is-now" if i == now else ""}"><p class="ss-step__n">{label}</p>'
                   f'<p class="ss-step__title">{title}{badge}</p><p class="ss-step__text">{text}</p></li>')
    st.html(f'<ol class="ss-steps">{"".join(lis)}</ol>')


@cache
def _data_uri(path):
    mime = "image/png" if path.suffix == ".png" else "image/jpeg"
    return f"data:{mime};base64," + base64.b64encode(path.read_bytes()).decode()


def image_uri(relative):
    return _data_uri(ASSETS / relative)


def guide(pose, text):
    """Karl's figure (pose: search, explain, calculate) with one or two sentences."""
    st.html(f'<div class="ss-guide"><img class="ss-guide__img" src="{image_uri(f"guide/karl_{pose}.png")}" '
            f'alt="Guide figure"><p class="ss-guide__text">{text}</p></div>')


def clip(name, caption):
    """A looping story clip (assets/clips/<name>.mp4), muted, with its still as poster."""
    st.video(str(ASSETS / "clips" / f"{name}.mp4"), loop=True, autoplay=True, muted=True)
    st.html(f'<p class="ss-media__cap">{caption}</p>')


def footer(sources):
    st.html(f'<footer class="ss-footer"><p class="ss-kicker">Solar Sentinel</p>'
            f'<p>{sources}<br>{DISCLAIMER}</p></footer>')


def esc(value):
    return html.escape(str(value))
