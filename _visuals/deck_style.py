"""Dark presentation style for matplotlib figures that go into the slide deck.

Usage in a notebook (first cell):
    import sys; sys.path.insert(0, "../../_visuals")
    import deck_style; deck_style.use()
    ...
    deck_style.save(fig, "avail")   # writes _visuals/presentation/dark/avail.png

Colours match the deck (project/deck.css): card background, beige labels, red accent.
"""
from pathlib import Path

import matplotlib as mpl
from matplotlib import font_manager
from matplotlib.colors import LinearSegmentedColormap

BG = "#141822"      # same tone as the deck's cards
TEXT = "#e9e6e2"
MUTED = "#a39d97"
GRID = "#2c313d"
BEIGE = "#d8c7bb"
RED = "#c8382c"     # storm / onset / the thing that matters
BLUE = "#6fa8dc"    # reference / quiet / comparison
TEAL = "#4fb3a9"

# sequential: dark card → beige → red, for counts and shares on a dark background
SEQ = LinearSegmentedColormap.from_list("deck_seq", [BG, "#3b4a63", "#8a7f86", BEIGE, RED])
# same ramp without its card-coloured end: for heatmap cells, where the lowest value must stay visible
SEQ_CELLS = LinearSegmentedColormap.from_list("deck_seq_cells", ["#2b3547", "#3b4a63", "#8a7f86", BEIGE, RED])
# diverging: blue (better) – card – red (worse)
DIV = LinearSegmentedColormap.from_list("deck_div", ["#2f6fb0", BLUE, BG, "#e08a6e", RED])

OUT = Path(__file__).parent / "presentation" / "dark"


def use():
    mpl.rcParams.update({
        "figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG,
        "text.color": TEXT, "axes.labelcolor": TEXT, "axes.edgecolor": GRID,
        "xtick.color": MUTED, "ytick.color": MUTED, "axes.titlecolor": TEXT,
        "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.prop_cycle": mpl.cycler(color=[RED, BLUE, BEIGE, TEAL, MUTED]),
        "font.family": "Fira Sans" if any(f.name == "Fira Sans" for f in font_manager.fontManager.ttflist) else "DejaVu Sans",
        "font.size": 13,
        "axes.titlesize": 16, "axes.titleweight": "bold", "axes.labelsize": 13,
        "legend.frameon": False, "legend.fontsize": 12,
        "figure.dpi": 110, "savefig.dpi": 200, "savefig.bbox": "tight",
    })
    for name, cmap in (("deck_seq", SEQ), ("deck_seq_cells", SEQ_CELLS), ("deck_div", DIV)):
        if name not in mpl.colormaps:
            mpl.colormaps.register(cmap)


def cell_text(cmap, norm, value):
    """Readable annotation colour for a heatmap cell: dark text on light cells, light text on dark ones."""
    r, g, b, _ = cmap(norm(value))
    return BG if 0.299 * r + 0.587 * g + 0.114 * b > 0.45 else TEXT


def save(fig, name):
    """Save a figure for the slides; returns the path."""
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{name}.png"
    fig.savefig(path)
    return path
