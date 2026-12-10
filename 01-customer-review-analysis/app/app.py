"""
Customer Review Analysis: Streamlit app.

    streamlit run app/app.py

Works without an API key (uses the saved Claude labels in output/ai_labels.csv).
Add a key in the sidebar to label a new review live.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent))
import evaluate  # noqa: E402
from baseline import baseline_sentiment, baseline_theme  # noqa: E402
from taxonomy import THEME_NAMES  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
st.set_page_config(page_title="Customer Review Analysis", layout="wide")


@st.cache_data
def load_all():
    summary = evaluate.main()
    df = evaluate.load()
    rm = {k: pd.read_csv(ROOT / "output" / f"roadmap_{k}.csv") for k in ("gold", "baseline", "ai")}
    per = pd.read_csv(ROOT / "output" / "per_theme.csv")
    return summary, df, rm, per


summary, df, rm, per = load_all()
name = lambda t: THEME_NAMES.get(t, t)  # noqa: E731

st.sidebar.title("Customer Review Analysis")
st.sidebar.caption("FitLoop is a fictional fitness app. 237 synthetic app-store reviews, Jun to Nov 2026.")
api_key = st.sidebar.text_input("Anthropic API key (optional)", type="password",
                                help="Only needed for the 'Try a review' tab.")

tab_rm, tab_cmp, tab_rev, tab_try = st.tabs(["Roadmap", "AI vs baseline", "Review explorer", "Try a review"])

# ------------------------------------------------------------------ roadmap
with tab_rm:
    st.header("Roadmap from customer feedback")
    st.caption("Priority = recent mentions x how painful they are x how fast they are growing. Built from Claude's labels.")
    ai_rm = rm["ai"]
    cols = st.columns(3)
    for col, bucket in zip(cols, ["Now", "Next", "Later"]):
        with col:
            st.subheader(bucket)
            for r in ai_rm[ai_rm.bucket == bucket].itertuples():
                issues = df[df.ai_theme == r.theme].ai_issue.value_counts().head(3)
                st.markdown(f"**{name(r.theme)}**  \nscore {r.priority_score} · {r.recent_mentions} recent · trend x{r.trend_x}")
                st.caption(" · ".join(f"{i} ({n})" for i, n in issues.items()))
    st.subheader("Mentions per month")
    m = df[df.ai_theme != "praise"].assign(month=pd.to_datetime(df.date).dt.to_period("M").astype(str))
    pivot = m.pivot_table(index="month", columns="ai_theme", values="review_id", aggfunc="count").fillna(0)
    st.line_chart(pivot.rename(columns=name))

# ------------------------------------------------------------------ compare
with tab_cmp:
    st.header("Does the AI beat the keyword baseline?")
    b, a = summary["baseline"], summary["ai"]
    c = st.columns(4)
    c[0].metric("Theme accuracy", f"{a['theme_accuracy']:.0%}", f"{a['theme_accuracy'] - b['theme_accuracy']:+.0%} vs baseline")
    c[1].metric("Sentiment accuracy", f"{a['sentiment_accuracy']:.0%}", f"{a['sentiment_accuracy'] - b['sentiment_accuracy']:+.0%} vs baseline")
    c[2].metric("Sync complaints found", f"{summary['sync_reviews_found']['ai']} / {summary['sync_reviews_found']['gold']}",
                f"baseline {summary['sync_reviews_found']['baseline']}", delta_color="off")
    c[3].metric("Reviews left untagged", a["unclassified"], f"baseline {b['unclassified']}", delta_color="off")
    st.warning("Claude's saved labels were made in the same session that wrote the synthetic data, so the AI "
               "scores are an upper bound. Re-run `python app/ai_classifier.py` with an API key for an independent score.")

    st.subheader("Recall per theme (share of each theme's reviews that were found)")
    st.bar_chart(per.set_index(per.theme.map(name))[["base_recall", "ai_recall"]]
                 .rename(columns={"base_recall": "Baseline", "ai_recall": "Claude"}), stack=False)

    st.subheader("Roadmap each method would produce")
    cols = st.columns(3)
    for col, (k, label) in zip(cols, [("gold", "Answer key"), ("baseline", "Keyword baseline"), ("ai", "Claude")]):
        col.markdown(f"**{label}**")
        col.dataframe(rm[k].assign(theme=rm[k].theme.map(name))[["rank", "theme", "bucket", "priority_score"]],
                      hide_index=True)

    st.subheader("Cost to label 1,000 reviews (estimate)")
    cost = summary["cost_usd_per_1000_reviews_estimate"]
    st.table(pd.DataFrame({
        "Method": ["Keyword baseline", "Claude Opus 5.5", "Claude Haiku 5.5", "PM by hand"],
        "Cost": ["$0", f"${cost['claude-opus-5-5']}", f"${cost['claude-haiku-5-5']}", f"~{cost['manual_pm_hours']} hours"],
    }))

# ------------------------------------------------------------------ explorer
with tab_rev:
    st.header("Where the methods disagree")
    only_wrong = st.checkbox("Only reviews where at least one method is wrong", value=True)
    view = df.copy()
    if only_wrong:
        view = view[(view.base_theme != view.gold_theme) | (view.ai_theme != view.gold_theme)
                    | (view.ai_sentiment != view.gold_sentiment)]
    st.caption(f"{len(view)} reviews")
    st.dataframe(view[["review_id", "date", "stars", "text", "gold_theme", "base_theme", "ai_theme",
                       "gold_sentiment", "base_sentiment", "ai_sentiment", "ai_issue"]],
                 hide_index=True, width="stretch")

# ------------------------------------------------------------------ try
with tab_try:
    st.header("Try a review")
    text = st.text_area("Paste a review", "Love the classes but since the update my Garmin runs never show up.")
    stars = st.slider("Stars", 1, 5, 3)
    if st.button("Analyse"):
        st.markdown(f"**Baseline:** {name(baseline_theme(text, stars))}, {baseline_sentiment(stars)}")
        if api_key:
            import anthropic
            from ai_classifier import classify_batch
            labels, _ = classify_batch(anthropic.Anthropic(api_key=api_key),
                                       pd.DataFrame([{"review_id": "NEW", "stars": stars, "text": text}]))
            l = labels[0]
            st.markdown(f"**Claude:** {name(l['theme'])}, {l['sentiment']} · _{l['issue']}_")
        else:
            st.info("Add an API key in the sidebar to see Claude's answer.")
