"""All generated images of _visuals/ in one script.

    uv run python _visuals/make_visuals.py              # everything
    uv run python _visuals/make_visuals.py sketch       # project_sketch.png
    uv run python _visuals/make_visuals.py animation    # animation/storm_impact.gif + keyframes (~1 min)
    uv run python _visuals/make_visuals.py replay       # presentation/replay_strongest_storm.png (needs _data and _models)
"""
import math
import sys
import textwrap
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.animation import FuncAnimation, PillowWriter  # noqa: E402
from matplotlib.patches import Arc, Circle, Ellipse, FancyArrowPatch, FancyBboxPatch, Rectangle  # noqa: E402

HERE = Path(__file__).resolve().parent


def make_sketch(OUT=HERE / "project_sketch.png"):
    """project_sketch.png: the chain Sun -> L1 -> Earth -> Kp -> impacts."""
    # (x center, title, body, color)
    STEPS = [
        (1.2, "1  SUN", "Eruption:\nflare (light)\nCME (plasma cloud)\nfast solar wind", "#f4a261"),
        (4.0, "2  SPACE", "Charged particles +\nmagnetic field\n300–800 km/s\n(storm: >1000 km/s)", "#e9c46a"),
        (6.8, "3  L1 SATELLITE", "DSCOVR / ACE\nmeasures every minute:\nBz, speed, density", "#8ecae6"),
        (9.6, "4  EARTH", "Magnetosphere\nBz < 0 → field opens\n→ energy flows in", "#90be6d"),
        (12.4, "5  GROUND", "Magnetometers\n→ K → Kp (0–9)\n→ NOAA G-scale", "#b5a7d6"),
    ]
    Y, W, H = 4.6, 2.3, 2.2

    fig, ax = plt.subplots(figsize=(16, 9), dpi=130)
    ax.set(xlim=(0, 14), ylim=(0, 9))
    ax.axis("off")
    fig.patch.set_facecolor("white")

    ax.text(7, 8.55, "SolarSentinel – from the Sun to a storm warning", ha="center", fontsize=22, weight="bold")
    ax.text(7, 8.05, "Goal: predict Kp every few minutes instead of every 3 hours", ha="center", fontsize=13, color="#444")

    for x, title, body, color in STEPS:
        ax.add_patch(FancyBboxPatch((x - W / 2, Y - H / 2), W, H, boxstyle="round,pad=0.05",
                                    fc=color, ec="#333", lw=1.5))
        ax.text(x, Y + 0.72, title, ha="center", fontsize=12.5, weight="bold")
        ax.text(x, Y - 0.25, body, ha="center", va="center", fontsize=10.5, linespacing=1.4)

    # arrows between boxes, with travel time and distance above
    LINKS = ["~150 million km\nlight: ~8 min\nCME: 1–3 days", "same particles\nkeep flying",
             "~1.5 million km\n30–90 min", "minutes"]
    for (x1, *_), (x2, *_), label in zip(STEPS, STEPS[1:], LINKS):
        ax.add_patch(FancyArrowPatch((x1 + W / 2 + 0.05, Y), (x2 - W / 2 - 0.05, Y),
                                     arrowstyle="-|>", mutation_scale=22, lw=2, color="#333"))
        ax.text((x1 + x2) / 2, Y + 1.5, label, ha="center", fontsize=9.5, color="#222")

    # the SolarSentinel window between L1 and Earth
    ax.add_patch(Rectangle((6.8 - W / 2 - 0.15, Y - H / 2 - 0.85), 9.6 - 6.8 + W + 0.3, H + 1.0,
                           fill=False, ec="#d62828", lw=2.5, ls="--"))
    ax.text(8.2, Y - H / 2 - 0.65, "SolarSentinel works here: 30–90 min warning time\n"
            "warning time = 1.5 million km ÷ solar wind speed", ha="center", fontsize=10.5,
            color="#d62828", weight="bold")

    # impacts table at the bottom
    ax.text(7, 1.95, "What a strong storm does", ha="center", fontsize=13, weight="bold")
    ROWS = [
        ("Kp 5–7  (G1–G3)", "aurora in the north, small grid fluctuations, GPS errors, satellite drag", "#f6bd60"),
        ("Kp 8  (G4 severe)", "voltage problems in the grid, GPS off for hours, HF radio disturbed", "#f28482"),
        ("Kp 9  (G5 extreme)", "grid collapse possible (Québec 1989), transformer damage, GPS off for days,\n"
                               "satellites sink, aurora over all of Germany (May 2024)", "#d62828"),
    ]
    for i, (kp, text, color) in enumerate(ROWS):
        y = 1.45 - i * 0.55
        ax.add_patch(FancyBboxPatch((0.4, y - 0.2), 2.6, 0.4, boxstyle="round,pad=0.03", fc=color, ec="none"))
        ax.text(1.7, y, kp, ha="center", va="center", fontsize=10.5, weight="bold", color="white" if i == 2 else "black")
        ax.text(3.2, y, text, va="center", fontsize=10.2)

    fig.savefig(OUT, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("saved", OUT)


def make_animation(OUT=HERE / "animation" / "storm_impact.gif", KEYS=HERE / "animation" / "keyframes"):
    """animation/storm_impact.gif: six scenes from the Sun to your computer, plus one key frame per scene."""
    # colors reused from the project sketch
    SUN, SPACE, L1C, EARTH, GROUND = "#f4a261", "#e9c46a", "#8ecae6", "#90be6d", "#b5a7d6"
    RED, AMBER, ROSE, INK, GREY, SEA, PAPER = "#d62828", "#f6bd60", "#f28482", "#222222", "#555555", "#5fa8d3", "#f7f5ee"
    SCALE_COLOR = {"R": AMBER, "S": ROSE, "G": GROUND}

    FPS = 8
    SECONDS = [4, 4.5, 5, 5, 5.5, 5.5]  # per scene, ~30 s total
    FRAMES = [int(s * FPS) for s in SECONDS]

    fig, ax = plt.subplots(figsize=(12.8, 7.2), dpi=100)
    fig.subplots_adjust(0, 0, 1, 1)
    fig.patch.set_facecolor("white")


    def ramp(t, a, b):
        """0 before a, 1 after b, linear in between."""
        return min(1.0, max(0.0, (t - a) / (b - a)))


    def box(x, y, w, h, fc, ec="#333", lw=1.3, alpha=1.0):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.06", fc=fc, ec=ec, lw=lw, alpha=alpha))


    def arrow(p1, p2, color=INK, lw=2.2, style="-|>", ls="-"):
        ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle=style, mutation_scale=20, lw=lw, color=color, ls=ls))


    def badge(x, y, letter):
        ax.add_patch(Circle((x, y), 0.24, fc=SCALE_COLOR[letter], ec="#333", lw=1))
        ax.text(x, y, letter, ha="center", va="center", fontsize=11, weight="bold")


    def sun(x, y, r):
        ax.add_patch(Circle((x, y), r * 1.25, fc=SUN, alpha=0.25, ec="none"))
        ax.add_patch(Circle((x, y), r, fc=SUN, ec="#c8742f", lw=1.5))


    def earth(x, y, r):
        ax.add_patch(Circle((x, y), r, fc=SEA, ec="#2f6f95", lw=1.5))
        ax.add_patch(Ellipse((x - r * 0.25, y + r * 0.2), r * 0.9, r * 0.6, fc=EARTH, ec="none"))
        ax.add_patch(Ellipse((x + r * 0.35, y - r * 0.35), r * 0.6, r * 0.5, fc=EARTH, ec="none"))


    def satellite(x, y, s=1.0):
        ax.add_patch(Rectangle((x - 0.18 * s, y - 0.18 * s), 0.36 * s, 0.36 * s, fc="#ddd", ec="#333", lw=1.2))
        for side in (-1, 1):
            ax.add_patch(Rectangle((x + side * 0.22 * s - (0.55 * s if side < 0 else 0), y - 0.1 * s),
                                   0.55 * s, 0.2 * s, fc=L1C, ec="#333", lw=1))


    def frame_base(n, title, sub, what, why):
        ax.clear()
        ax.set(xlim=(0, 16), ylim=(0, 9))
        ax.axis("off")
        ax.text(0.4, 8.45, f"{n}  {title}", fontsize=22, weight="bold", color=INK, va="center")
        ax.text(0.4, 7.9, sub, fontsize=13, color=GREY, va="center")
        for k in range(6):  # scene progress dots
            ax.add_patch(Circle((13.4 + k * 0.42, 8.45), 0.13, fc=RED if k == n - 1 else "#ddd", ec="none"))
        box(0.4, 0.3, 15.2, 1.2, PAPER, ec="#bbb", lw=1)
        ax.text(0.6, 1.12, "What happens:  ", fontsize=12, weight="bold", va="center")
        ax.text(2.7, 1.12, what, fontsize=12, va="center")
        ax.text(0.6, 0.62, "Why it matters:", fontsize=12, weight="bold", va="center", color=RED)
        ax.text(2.7, 0.62, why, fontsize=12, va="center")


    # ---------------------------------------------------------------- scene 1
    def scene_sun(t):
        frame_base(1, "The Sun erupts", "A flare (flash of light) and a CME (cloud of plasma) leave the Sun",
                   "Twisted magnetic fields on the Sun snap. Energy comes out as a flash (flare) and a thrown-out cloud (CME).",
                   "One eruption sends THREE different things to Earth. Each one causes different damage.")
        sun(3.2, 4.7, 1.8)
        flare = ramp(t, 0.05, 0.35)
        if flare:  # flash on the limb with rays
            fx, fy = 4.55, 5.85
            ax.add_patch(Circle((fx, fy), 0.25 + 0.25 * flare, fc="#fff3b0", ec=AMBER, lw=2))
            for k in range(7):
                ang = -1.0 + k * 0.33
                L = 0.4 + 1.3 * flare
                ax.plot([fx + 0.5 * math.cos(ang), fx + L * math.cos(ang)],
                        [fy + 0.5 * math.sin(ang), fy + L * math.sin(ang)],
                        color=AMBER, lw=3)
            ax.text(6.6, 7.0, "FLARE = flash of light\n(X-rays and UV)", fontsize=14, weight="bold", color="#b5651d")
        cme = ramp(t, 0.3, 1.0)
        if cme:
            cx = 5.6 + 4.5 * cme
            ax.add_patch(Ellipse((cx, 4.6), 1.5 + 2.2 * cme, 2.2 + 2.0 * cme, fc=ROSE, alpha=0.45, ec=RED, lw=2))
            for dy in (-0.5, 0, 0.5):  # magnetic field lines inside the cloud
                ax.add_patch(Arc((cx, 4.6 + dy), 0.9 + 1.4 * cme, 0.6, theta1=0, theta2=180, color=RED, lw=1.2))
            ax.text(12.2, 4.6, "CME =\ncoronal mass ejection:\na cloud of plasma\nwith its own magnetic\nfield, billions of tonnes",
                    fontsize=13, weight="bold", color=RED, va="center", linespacing=1.4)


    # ---------------------------------------------------------------- scene 2
    MESSENGERS = [  # lane y, name, arrival fraction of the scene, arrival text, color
        (6.5, "1  Light: X-rays + UV", 0.12, "arrives after 8 min", AMBER),
        (4.8, "2  Fast particles (protons)", 0.45, "arrives after ~10 min to hours", ROSE),
        (3.1, "3  CME cloud (plasma + magnetic field)", 1.0, "arrives after 15 h to 3 days\n(mostly 1–3 days)", RED),
    ]


    def scene_messengers(t):
        frame_base(2, "Three messengers race to Earth", "Same start, very different speeds  –  Sun to Earth: 150 million km",
                   "All three leave at the same moment. Light is fastest, the CME cloud is the slowest (250–3000 km/s).",
                   "Light and fast particles give no warning time. Only the slow CME can be seen coming.")
        sun(0.9, 4.8, 1.4)
        earth(15.1, 4.8, 0.6)
        for y, name, arrive, when, color in MESSENGERS:
            ax.plot([2.4, 14.2], [y, y], color="#ccc", lw=1.5, ls="--")
            ax.text(2.5, y + 0.5, name, fontsize=12.5, weight="bold", color=INK)
            p = ramp(t, 0, arrive)
            x = 2.4 + (14.0 - 2.4) * p
            if color == AMBER:
                ax.plot([x - 0.9, x], [y, y], color=AMBER, lw=5)
            elif color == ROSE:
                for k in range(5):
                    ax.add_patch(Circle((x - k * 0.25, y + (0.12 if k % 2 else -0.12)), 0.09, fc=ROSE, ec=RED))
            else:
                ax.add_patch(Ellipse((x - 0.3, y), 0.8, 0.75, fc=ROSE, alpha=0.6, ec=RED, lw=2))
            if p >= 1:
                ax.text(13.9, y - 0.55, when, fontsize=12, color=RED if color == RED else GREY, ha="right", va="top",
                        weight="bold")


    # ---------------------------------------------------------------- scene 3
    def scene_l1(t):
        frame_base(3, "L1: the early-warning point", "Satellites DSCOVR and ACE measure the solar wind 1.5 million km before Earth",
                   "The CME passes the L1 satellite. It measures the magnetic field Bz, speed and density every minute.",
                   "Bz south = Earth's shield opens. Warning time = 1.5 million km ÷ solar wind speed.")
        # red SolarSentinel window between L1 and Earth
        ax.add_patch(Rectangle((5.0, 4.75), 10.6, 2.55, fill=False, ec=RED, lw=2.5, ls="--"))
        ax.text(10.3, 6.95, "SolarSentinel warning window: about 30–90 min  (very fast storms: ~15 min)",
                fontsize=12.5, weight="bold", color=RED, ha="center")
        cx = -1.0 + 7.5 * ramp(t, 0, 0.55)
        ax.add_patch(Ellipse((cx, 5.7), 1.6, 2.2, fc=ROSE, alpha=0.5, ec=RED, lw=2))
        ax.text(max(cx, 0.5), 6.2, "CME", fontsize=13, weight="bold", color=RED, ha="center")
        satellite(6.0, 5.7)
        ax.text(6.0, 5.05, "L1: DSCOVR / ACE", ha="center", fontsize=11.5, weight="bold")
        earth(14.6, 5.7, 0.6)
        ax.text(14.6, 4.95, "Earth", ha="center", fontsize=11.5, weight="bold")
        arrow((7.0, 5.7), (13.8, 5.7), color=GREY, lw=1.5, style="<|-|>")
        ax.text(10.4, 5.85, "1.5 million km", ha="center", fontsize=11.5, color=GREY)
        # live Bz trace (drawn as the CME passes)
        x0, x1, y0 = 0.9, 9.0, 3.2
        ax.plot([x0, x1], [y0, y0], color="#999", lw=1)
        ax.text(x0 - 0.1, 4.45, "Bz [nT]", fontsize=11, ha="left", color=GREY)
        ax.text(x1 + 0.1, y0, "time", fontsize=10.5, va="center", color=GREY)
        n = int(80 * ramp(t, 0.15, 0.95))
        xs = [x0 + (x1 - x0) * k / 79 for k in range(n)]
        ys = [y0 + (0.5 if k < 35 else -1.1) for k in range(n)]
        ax.plot(xs[:36], ys[:36], color=SEA, lw=3)
        ax.plot(xs[34:], ys[34:], color=RED, lw=3)
        ax.text(x0 + 0.1, 3.9, "north (+): shield closed", fontsize=11, color=SEA)
        if n >= 36:
            ax.text(5.2, 1.75, "SOUTH (−): shield opens!", fontsize=12, weight="bold", color=RED)
        if t > 0.7:
            box(10.0, 2.0, 5.5, 2.25, "#fdecea", ec=RED)
            ax.text(12.75, 3.15, "SolarSentinel model:\nBz, speed, density at L1\n→ Kp forecast ~1 h ahead",
                    ha="center", va="center", fontsize=12.5, weight="bold")


    # ---------------------------------------------------------------- scene 4
    def scene_shields(t):
        frame_base(4, "The shields: what is blocked, what gets through",
                   "Magnetosphere (magnetic bubble), ionosphere (charged air layer), atmosphere (air)",
                   "With Bz south the magnetosphere opens at the front. X-rays stop high up and never reach the ground.",
                   "People on the ground are safe. Satellites, astronauts and polar flights have less protection.")
        ex, ey = 7.4, 4.75
        opening = 28 * ramp(t, 0.35, 0.7)  # gap at the front (sunward side) in degrees
        ax.add_patch(Arc((ex + 0.6, ey), 6.4, 4.6, theta1=180 + opening, theta2=180 - opening + 360, color=SEA, lw=3))
        ax.text(ex + 0.6, ey + 2.5, "magnetosphere", ha="center", fontsize=11.5, color=SEA, weight="bold")
        ax.add_patch(Circle((ex, ey), 1.35, fill=False, ec=GROUND, lw=2.5, ls="--"))
        ax.add_patch(Circle((ex, ey), 1.05, fc="#d8eef8", ec="#9ccbe0", lw=1))
        earth(ex, ey, 0.85)
        ax.text(ex + 1.5, ey + 0.15, "ionosphere", fontsize=10.5, color="#7a6aa8", weight="bold")
        ax.text(ex + 1.5, ey - 0.3, "atmosphere", fontsize=10.5, color="#3d8fb5", weight="bold")
        # incoming messengers
        a = ramp(t, 0.0, 0.3)
        if a:
            arrow((0.6, 6.5), (0.6 + (ex - 1.2 - 0.6) * a, 6.5 - (6.5 - ey - 0.9) * a), color=AMBER, lw=4)
            ax.text(0.6, 6.75, "X-rays", fontsize=12, weight="bold", color="#b5651d")
            if a >= 1:
                ax.text(ex - 1.3, ey + 0.95, "✕", fontsize=20, color=RED, ha="center", va="center", weight="bold")
        b = ramp(t, 0.15, 0.45)
        if b:
            arrow((0.6, 3.2), (0.6 + (ex - 0.25 - 0.6) * b, 3.2 + (ey - 1.2 - 3.2) * b), color=ROSE, lw=3)
            ax.text(0.6, 2.75, "protons → steered to the poles", fontsize=12, weight="bold", color=RED)
        c = ramp(t, 0.45, 0.9)
        if c:
            arrow((0.6, ey), (0.6 + (ex - 1.5 - 0.6) * c, ey), color=RED, lw=5)
            ax.text(0.6, ey + 0.25, "CME, Bz south", fontsize=12, weight="bold", color=RED)
        # right: blocked vs gets through
        box(11.6, 4.95, 4.0, 2.35, "#e6f2df", ec=EARTH)
        ax.text(11.75, 7.05, "BLOCKED", fontsize=12.5, weight="bold", color="#3b7d23", va="center")
        ax.text(11.75, 6.75, "• X-rays: absorbed 60–90 km up\n• most protons: by field + air\n"
                "• solar wind when Bz is north", fontsize=11, va="top", linespacing=1.5)
        if t > 0.5:
            box(11.6, 1.95, 4.0, 2.7, "#fdecea", ec=RED)
            ax.text(11.75, 4.4, "GETS THROUGH / CAUSES", fontsize=12.5, weight="bold", color=RED, va="center")
            ax.text(11.75, 4.1, "• radio waves absorbed (D-layer)\n• storm energy when Bz south\n"
                    "• currents in ionosphere →\n   ground magnetic field changes\n• few particles at flight height",
                    fontsize=11, va="top", linespacing=1.45)


    # ---------------------------------------------------------------- scene 5
    IMPACTS = [  # title, scales, text
        ("Power grid", "G", "Changing magnetic field makes an electric field in the ground (Faraday). "
                            "Extra current (GIC) flows in long lines. Transformers heat up. "
                            "Québec 1989: 6 million people, 9 h without power."),
        ("GPS / navigation", "G", "Ionosphere becomes patchy. Satellite signals are delayed. "
                                  "Position errors, lost signal. G4: hours, G5: days."),
        ("Shortwave radio", "R", "Flare X-rays charge up the D-layer. Shortwave (HF) is absorbed. "
                                 "Blackout on the sunny side for minutes to hours."),
        ("Satellites", "SG", "S: protons flip bits in memory chips (single event upset). "
                             "G: hot, thicker upper air pulls satellites down. Starlink 2022: 38 of 49 lost."),
        ("Aircraft", "SR", "Polar routes: more radiation dose for crews. HF radio lost, "
                           "flights are re-routed. Rare bit flips in avionics (neutrons)."),
    ]
    CAUSE = {"Power grid": "CME, 1–3 days", "GPS / navigation": "CME (+ flare)", "Shortwave radio": "flare light, 8 min",
             "Satellites": "protons + CME", "Aircraft": "protons + flare"}


    def scene_impacts(t):
        frame_base(5, "Impacts on Earth", "Each messenger hits a different system  –  NOAA scales: R radio, S radiation, G geomagnetic",
                   "X-rays → radio.  Particles → electronics in space and in planes.  CME → grid, GPS, satellite drag.",
                   "Kp (what SolarSentinel forecasts) drives the G-scale: G1 = Kp 5 ... G5 = Kp 9.")
        shown = int(len(IMPACTS) * ramp(t, 0, 0.75)) + 1
        for k, (title, scales, text) in enumerate(IMPACTS[:shown]):
            x = 0.45 + k * 3.07
            box(x, 1.95, 2.85, 5.3, PAPER, ec="#999")
            ax.text(x + 0.12, 6.9, title, fontsize=13, weight="bold", va="center")
            for j, s in enumerate(scales):
                badge(x + 2.55 - j * 0.55, 6.25, s)
            ax.text(x + 0.12, 5.75, textwrap.fill(text, 25), fontsize=11, va="top", linespacing=1.4)
            ax.text(x + 0.12, 2.15, "caused by:\n" + CAUSE[title], fontsize=11, weight="bold", color=RED, va="bottom")


    # ---------------------------------------------------------------- scene 6
    CHAIN = ["Storm (Kp 8–9)", "Extra current (GIC) in power lines", "Transformer fails / grid trips",
             "Power cut, no internet, wrong GPS time", "Your PC is off or offline"]


    def scene_device(t):
        frame_base(6, "The end device: why your PC fails", "On the ground: indirect.  In space: real bit flips from particles",
                   "A magnetic storm does not change the bits in your PC. It cuts power, GPS time and networks.",
                   "Protect grid and satellites (with early warning like SolarSentinel) and the end device stays safe.")
        # left: indirect chain
        ax.text(0.5, 7.25, "Your PC on the ground", fontsize=14, weight="bold", color=INK)
        shown = int(len(CHAIN) * ramp(t, 0, 0.5)) + 1
        for k, label in enumerate(CHAIN[:shown]):
            y = 6.45 - k * 0.98
            box(0.6, y - 0.32, 5.3, 0.64, GROUND if k < 4 else "#ddd", ec="#555")
            ax.text(3.25, y, label, ha="center", va="center", fontsize=11.5, weight="bold" if k == 4 else None)
            if k:
                arrow((3.25, y + 0.66), (3.25, y + 0.36), lw=1.8)
        # middle: satellite chip with a bit flip
        ax.text(6.6, 7.25, "Memory chip in a satellite", fontsize=14, weight="bold", color=INK)
        bits = [0, 1, 1, 0, 1, 0, 0, 1]
        hit = ramp(t, 0.35, 0.6)
        for k, b in enumerate(bits):
            flipped = k == 3 and hit >= 1
            ax.add_patch(Rectangle((6.7 + k * 0.62, 5.2), 0.52, 0.7, fc=ROSE if flipped else "#eee", ec="#555"))
            ax.text(6.96 + k * 0.62, 5.55, "1" if flipped else str(b), ha="center", va="center", fontsize=15,
                    weight="bold", color=RED if flipped else INK)
        if 0 < hit < 1:  # proton flying in
            ax.add_patch(Circle((6.7 + 3 * 0.62 + 0.26 + 2.0 * (1 - hit), 5.55 + 1.2 * (1 - hit)), 0.13, fc=RED))
        if hit >= 1:
            ax.text(6.7, 4.75, "A proton leaves electric charge in one cell:\n0 becomes 1  =  single event upset",
                    fontsize=11.5, va="top", color=RED)
        # myth box
        if t > 0.65:
            box(6.7, 1.95, 8.9, 2.1, "#fff7e0", ec=AMBER, lw=2)
            ax.text(6.9, 3.75, "Myth:", fontsize=12.5, weight="bold", color=RED, va="center")
            ax.text(8.0, 3.75, "\"magnetic waves change the bits in my computer\"", fontsize=12.5, va="center",
                    style="italic")
            ax.text(6.9, 3.35, "Fact:", fontsize=12.5, weight="bold", color="#3b7d23", va="top")
            ax.text(8.0, 3.35, "The storm's magnetic field changes far too slowly and\nweakly to flip a bit. "
                    "Bit flips come from fast particles.\nOn the ground they are rare (cosmic-ray neutrons).",
                    fontsize=12, va="top", linespacing=1.4)


    SCENES = [scene_sun, scene_messengers, scene_l1, scene_shields, scene_impacts, scene_device]
    STARTS = [sum(FRAMES[:k]) for k in range(len(FRAMES))]


    def draw(i):
        k = max(j for j, s in enumerate(STARTS) if s <= i)
        SCENES[k]((i - STARTS[k]) / (FRAMES[k] - 1))


    KEYS.mkdir(exist_ok=True)
    for k, scene in enumerate(SCENES, 1):
        scene(1.0)
        fig.savefig(KEYS / f"scene_{k}.png", facecolor="white")
    FuncAnimation(fig, draw, frames=sum(FRAMES)).save(OUT, writer=PillowWriter(fps=FPS))
    mb = OUT.stat().st_size / 1e6
    print(f"saved {OUT} ({sum(FRAMES)} frames, {sum(FRAMES) / FPS:.0f} s, {mb:.1f} MB)")
    assert mb <= 8, "GIF too large: lower FPS or dpi"
    plt.close(fig)


def make_replay(OUT=HERE / "presentation" / "replay_strongest_storm.png"):
    """Presentation chart: actual Kp and every model around the strongest storm of the test years."""
    import pandas as pd
    sys.path.insert(0, str(HERE))
    import dashboard_logic as L
    models = L.load_models()
    ranked = L.ranked_models(L.load_results(), models)
    test = L.replay_data(models)
    peak = test["target"].idxmax()
    w = test.loc[peak - pd.Timedelta(days=2): peak + pd.Timedelta(days=2)]
    plt.rcParams.update({"font.size": 13, "axes.edgecolor": "#3a3f4a", "axes.labelcolor": "#d8c7bb",
                         "xtick.color": "#a39d97", "ytick.color": "#a39d97", "text.color": "#e9e6e2"})
    fig, ax = plt.subplots(figsize=(12, 5.2), facecolor="none")
    ax.set_facecolor("none")
    ax.plot(w.index, w["target"], color="#e9e6e2", lw=3, marker="o", label="actual Kp")
    for name, c in zip(ranked, ["#c8382c", "#d8c7bb", "#6b7a99"]):
        ax.plot(w.index, w[name], color=c, lw=2, marker=".", label=name)
    ax.axhline(L.STORM, color="#c8382c", ls="--", lw=1)
    ax.text(w.index[0], L.STORM + .15, "storm (Kp ≥ 5)", color="#c8382c", fontsize=11)
    ax.set_ylabel("Kp"); ax.set_ylim(0, 9.5); ax.grid(alpha=.15)
    ax.legend(frameon=False, loc="upper left", ncol=4)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    fig.tight_layout()
    fig.savefig(OUT, dpi=110, transparent=True)
    plt.close(fig)
    plt.rcdefaults()
    print("saved", OUT, "storm", peak)


JOBS = {"sketch": make_sketch, "animation": make_animation, "replay": make_replay}

if __name__ == "__main__":
    for name in sys.argv[1:] or JOBS:
        JOBS[name]()
