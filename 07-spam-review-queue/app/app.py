"""
Spam Review Queue: Streamlit app.

    streamlit run app/app.py

Needs no API key and no internet. The AI model uses WordLlama (16 MB), which ships inside the
`wordllama` pip package. If it is missing, the app uses the saved scores in output/, and
"Try a review" shows the rules only.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent))
import evaluate  # noqa: E402
from baseline import rules_fired  # noqa: E402
from model import SpamModel, load_wordllama  # noqa: E402
from queue_policy import AUTO_REMOVE_AT, CAPACITY  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
st.set_page_config(page_title="Spam Review Queue", layout="wide")
NAMES = {"rules": "Spam rules", "ai": "AI model", "ai_plus_advert_rules": "AI + advert rules"}


@st.cache_data
def load_all():
    summary = evaluate.main()
    o = ROOT / "output"
    return (summary, pd.read_csv(o / "results.csv", keep_default_na=False), pd.read_csv(o / "capacity_tradeoff.csv"),
            pd.read_csv(o / "auto_remove_dial.csv"))


@st.cache_resource
def load_model():
    m = load_wordllama()
    return SpamModel(pd.read_csv(ROOT / "data" / "history_reviews.csv"), m) if m else None


summary, df, cap, dial = load_all()
model = load_model()
r, a = summary["rules"], summary["ai"]

st.sidebar.title("Spam Review Queue")
st.sidebar.caption(f"Forkcast is a fictional restaurant review site. One day: {summary['reviews_today']:,} synthetic reviews, "
                   f"{summary['spam_today']} of them spam. Moderators can check {CAPACITY} a day.")

tab_cap, tab_cmp, tab_dial, tab_try, tab_x = st.tabs(
    ["Capacity trade-off", "Rules vs AI", "Auto-remove dial", "Try a review", "Mistakes"])

with tab_cap:
    st.header("How much spam gets through, for a given moderation team?")
    c = st.select_slider("Reviews the moderators can check per day", options=sorted(cap.capacity.unique()), value=CAPACITY)
    row = cap[cap.capacity == c].set_index("method")
    k = st.columns(3)
    for col, m in zip(k, ("rules", "ai", "ai_plus_advert_rules")):
        x = row.loc[m]
        col.subheader(NAMES[m])
        col.metric("Spam published", int(x.spam_published), f"of {summary['spam_today']}", delta_color="off")
        col.caption(f"{int(x.spam_removed_automatically)} removed automatically · {int(x.spam_caught_by_moderators)} caught by moderators · "
                    f"{int(x.genuine_reviews_in_moderator_queue)} genuine reviews checked and approved · "
                    f"{int(x.genuine_removed_without_a_human)} genuine reviews removed without a human")
    st.line_chart(cap.pivot(index="capacity", columns="method", values="spam_published").rename(columns=NAMES))

with tab_cmp:
    st.header(f"At {CAPACITY} moderated reviews a day")
    k = st.columns(4)
    k[0].metric("Spam stopped", f"{a['spam_stopped_share']:.0%}", f"{a['spam_stopped_share'] - r['spam_stopped_share']:+.0%} vs rules")
    k[1].metric("Spam published", a["spam_published"], f"rules: {r['spam_published']}", delta_color="off")
    k[2].metric("Genuine reviews removed without a human", a["genuine_removed_without_a_human"],
                f"rules: {r['genuine_removed_without_a_human']}", delta_color="off")
    k[3].metric("Moderators needed to stop 95% of spam", f"{a['moderator_hours_for_that']} h/day",
                f"rules: {r['moderator_hours_for_that']} h/day", delta_color="off")
    st.warning("Synthetic data from one author, so treat the AI numbers as a best case. On wording it had never seen, "
               f"the AI let through {a['spam_published_by_wording']['new_phrasing']} spam reviews "
               f"(rules: {r['spam_published_by_wording']['new_phrasing']}).")
    st.subheader("Spam published, by kind")
    st.bar_chart(pd.DataFrame({"Spam rules": r["spam_published_by_kind"], "AI model": a["spam_published_by_kind"]}), stack=False)

with tab_dial:
    st.header("When should the AI remove a review on its own?")
    st.caption("Lower = more spam removed with no human, but genuine reviews start being removed too. "
               f"Chosen: {AUTO_REMOVE_AT}.")
    st.dataframe(dial, hide_index=True)
    st.line_chart(dial.set_index("auto_remove_at")[["spam_removed", "genuine_removed"]])

with tab_try:
    st.header("Try a review")
    text = st.text_area("Review text", "Absolutely the best restaurant in the city. Everyone must go here!!!")
    c1, c2, c3 = st.columns(3)
    stars = c1.slider("Stars", 1, 5, 5)
    age = c2.number_input("Account age (days)", 0, 5000, 2)
    n = c3.number_input("Reviews by this account", 1, 500, 1)
    row = pd.DataFrame([{"review_id": "NEW", "restaurant": "Ember Grill", "stars": stars, "text": text,
                         "account_age_days": age, "account_reviews": n, "posted_in_burst": False}])
    fired = rules_fired(next(row.itertuples()))
    st.markdown(f"**Rules fired:** {', '.join(fired) or 'none'}")
    if model is not None:
        p = model.predict(row)[0]
        st.markdown(f"**AI spam probability:** {p:.0%} → " + ("removed automatically" if p >= AUTO_REMOVE_AT
                                                             else "goes to the moderator queue if there is room" if p >= 0.5 else "published"))
    else:
        st.info("Install wordllama to see the AI's score.")

with tab_x:
    st.header("Spam that got through, and genuine reviews that were removed")
    st.dataframe(pd.read_csv(ROOT / "output" / "mistakes.csv", keep_default_na=False)[
        ["review_id", "text", "stars", "account_age_days", "is_spam", "spam_kind", "phrasing", "base_rules", "base_action",
         "ai_spam_probability", "ai_action"]], hide_index=True, width="stretch")
