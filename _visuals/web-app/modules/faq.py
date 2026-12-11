"""FAQ: the questions an audience asks, the first seven open, the rest found by keywords."""
import json
import re

import streamlit as st

from kit import ui
from core.assets import APP_DIR

SHOWN = 7


@st.cache_data
def questions():
    return json.loads((APP_DIR / "assets" / "faq.json").read_text(encoding="utf-8"))


def score(item, words):
    """How many search words hit the question, its keywords or its topic (the question counts double)."""
    q, extra = item["q"].lower(), " ".join(item["keywords"] + [item["topic"], item["a"]]).lower()
    return sum(2 * (w in q) + (w in extra) for w in words)


faq = questions()
ui.hero("Behind it", "Questions and answers",
        f"The {SHOWN} questions we hear most are answered below. For all {len(faq)}, type a few words in the search: "
        "the best matches appear.", number="FAQ")

text = st.text_input("Search all questions", placeholder="Type a few words, e.g. accuracy, aurora, L1, RMSE",
                     key="faq-search", icon=":material/search:")
STOP = {"why", "and", "not", "the", "how", "what", "was", "ist", "der", "die", "das", "und", "wie", "warum"}
words = [w for w in re.findall(r"[\wäöüß-]+", text.lower()) if len(w) > 2 and w not in STOP or w in ("l1", "kp")]
if words:
    hits = sorted(((score(it, words), i) for i, it in enumerate(faq)), key=lambda t: (-t[0], t[1]))
    hits = [faq[i] for s, i in hits if s > 0][:8]
    if not hits:
        st.caption("No question matches these words. Try a shorter or more general word.")
    for item in hits:
        with st.expander(item["q"], expanded=len(hits) == 1):
            st.write(item["a"])
            st.caption(item["topic"])
else:
    topics = sorted({it["topic"] for it in faq})
    st.caption(f"{len(faq)} questions on: {', '.join(topics)}.")
    ui.h2("The questions we hear most")
    for item in faq[:SHOWN]:
        with st.expander(item["q"], expanded=True):
            st.write(item["a"])

ui.footer("Answers: Solar Sentinel team, from the test results and the sources named on each page.")
