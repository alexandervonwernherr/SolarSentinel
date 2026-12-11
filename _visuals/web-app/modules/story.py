"""Sun to Earth: what happens between the Sun and us, in four short chapters."""
import streamlit as st

from kit import ui

SOURCES = ("Physics: textbook values (NOAA SWPC, Parker model), rounded. Historic events: NOAA SWPC and published "
           "accounts. Clips: Solar Sentinel.")

ui.hero("Story", "What happens between the Sun and us?",
        "A knot of magnetic field snaps on the Sun. Days later its field can open a door into Earth's own field, "
        "and the storm that follows can reach the power grid. Solar Sentinel watches the last hour of that journey.",
        number="Sun to Earth")

ui.guide("explain", "Think of a garden hose. The Sun sprays out a gust of water, and we can only see how hard it "
                    "hits once it reaches a gauge in front of our house. The gauge sits 1.5 million km upstream, "
                    "and that gives us about an hour.")

ui.h2("1 · The knot snaps")
ui.clip("clip1_knot_snaps", "The Sun's churning plasma winds its magnetic field up like a spring until it snaps.")
st.write("The Sun is hot, electrically charged gas, and its motion twists the magnetic field in it. A twisted field "
         "stores energy, like a wound spring. When the twist snaps, the energy is released as a flare and often a "
         "coronal mass ejection (CME), a huge cloud of gas thrown into space.")

ui.h2("Three messengers, one trip")
ui.steps([
    ("About 8 min", "Light", "The flash of the flare reaches Earth at the speed of light. It cannot be used as a "
                             "warning for the storm itself."),
    ("Tens of minutes to hours", "Fast particles", "Charged particles from the flare arrive next. They are a "
                                                   "hazard for satellites and astronauts."),
    ("1 to 3 days", "The CME", "The cloud itself is slow. It carries the magnetic field that can cause the storm."),
    ("About 1 hour", "The L1 point", "Spacecraft at L1, 1.5 million km from Earth towards the Sun, measure the "
                                     "solar wind before it arrives. That is our warning time."),
])

ui.h2("2 · Bz south opens the door")
ui.clip("clip2_bz_door", "Field pointing south meets Earth's field, which points north on the sunward side. "
                         "The field lines join (reconnection).")
st.write("Bz is the north-south direction of the magnetic field in the solar wind. If Bz points north, the fields "
         "slide past each other and Earth stays shielded. If Bz points south, the two fields join and the solar "
         "wind can feed energy into Earth's field. A strong, long southward Bz is what makes a storm.")

ui.h2("3 · The path of least resistance")
ui.clip("clip3_ground_current", "A changing magnetic field drives currents in the ground. Long wires give them an "
                                "easy path.")
st.write("A magnetic field that changes quickly drives electric currents in the ground. They prefer long conductors: "
         "once telegraph wires, today power lines and pipelines. The extra current can overheat transformers. "
         "In March 1989 this left millions of people in Québec without power for hours.")

ui.h2("4 · Faster than expected")
ui.clip("clip4_history", "1859, 1972, 1989 and 2024: storms have surprised us before.")
st.write("In 1859 the Carrington storm made telegraph machines spark. In August 1972 a solar cloud arrived in about "
         "15 hours, much faster than forecasters expected, and sea mines exploded off Vietnam. In May 2024 aurora "
         "was seen across Germany and even further south. A spacecraft at L1 now sees such a cloud about an hour before it hits.")

ui.note("a warning does not stop a storm, but it lets operators prepare, for example by switching a transformer "
        "off before the current arrives.")
ui.h2("This last hour is what Solar Sentinel forecasts")
ui.home_link("See the live forecast for the next three hours")
ui.footer(SOURCES)
