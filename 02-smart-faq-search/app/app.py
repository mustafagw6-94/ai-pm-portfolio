"""
Smart FAQ Search: Streamlit app.

    streamlit run app/app.py

Needs no API key and no internet. The semantic model (WordLlama, 16 MB) ships inside the
`wordllama` pip package. If it is missing, the comparison tabs still work from the saved
results in output/, and the live search shows keyword results only.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent))
import evaluate  # noqa: E402
from search import KeywordSearch, SemanticSearch, hybrid_scores, load_wordllama  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
st.set_page_config(page_title="Smart FAQ Search", layout="wide")

LABELS = {"keyword": "Keyword search", "semantic": "Semantic search", "hybrid": "Hybrid"}
OUTCOME_LABELS = {"right_first": "Right article first", "handed_off": "Said 'no match' (to support)",
                  "wrong_answer": "Wrong article shown", "correct_no_match": "Correctly said 'no match'"}


@st.cache_data
def load_results():
    summary = evaluate.main()
    df = pd.read_csv(ROOT / "output" / "results.csv", keep_default_na=False)
    by_type = pd.read_csv(ROOT / "output" / "by_question_type.csv")
    return summary, df, by_type


@st.cache_resource
def load_engines():
    faq = pd.read_csv(ROOT / "data" / "faq.csv")
    model = load_wordllama()
    return faq, KeywordSearch(faq), (SemanticSearch(faq, model) if model else None)


summary, df, by_type = load_results()
faq, kw_engine, sem_engine = load_engines()
title = dict(zip(faq.faq_id, faq.title))
title["NONE"] = "(no article answers this)"
thr = summary["thresholds"]

st.sidebar.title("Smart FAQ Search")
st.sidebar.caption(f"ShopNest is a fictional online shop. {summary['articles']} help-centre articles and "
                   f"{summary['questions']} synthetic customer questions with a planted correct answer.")
if sem_engine is None:
    st.sidebar.warning("wordllama is not installed, so live search shows keyword results only. "
                       "Run `pip install -r requirements.txt`.")

tab_try, tab_cmp, tab_q, tab_faq = st.tabs(["Try a search", "Keyword vs semantic", "Question explorer", "Help centre"])

# ------------------------------------------------------------------ try
with tab_try:
    st.header("Ask the help centre")
    examples = ["I want you to remove all my data and close everything",  # semantic wins
                "money back when",                                        # semantic wins
                "i was chargde tiwce",                                    # typo: keyword finds nothing
                "Is shipping free or do I pay extra?",                    # semantic has it at #2, not #1
                "Where is my stuff right now?",                           # both miss
                "Do you offer gift wrapping?"]                            # not in the help centre
    pick = st.selectbox("Pick an example or type your own below", examples)
    query = st.text_input("Question", pick)
    if query:
        k = kw_engine.scores(query)
        results = {"keyword": k}
        if sem_engine is not None:
            s = sem_engine.scores(query)
            results |= {"semantic": s, "hybrid": hybrid_scores(k, s)}
        cols = st.columns(3)
        for col, (m, sc) in zip(cols, results.items()):
            with col:
                st.subheader(LABELS[m])
                top = pd.Series(sc, index=faq.faq_id).sort_values(ascending=False).head(3)
                if top.iloc[0] < thr[m] or top.iloc[0] <= 0:
                    st.error("No good match. Showing: **Contact support**")
                    st.caption(f"Top confidence {top.iloc[0]:.2f} is below the cut-off of {thr[m]}.")
                else:
                    for i, (fid, v) in enumerate(top.items(), 1):
                        if v <= 0:
                            break
                        body = faq.set_index("faq_id").body[fid]
                        (st.success if i == 1 else st.info)(f"**{i}. {title[fid]}**  \nconfidence {v:.2f}")
                        if i == 1:
                            st.caption(body)
    st.caption("Confidence: keyword uses the BM25 score (no fixed maximum); semantic and hybrid run from 0 to 1. "
               "The cut-offs were chosen to give the most questions a good outcome (see the comparison tab).")

# ------------------------------------------------------------------ compare
with tab_cmp:
    st.header("Does semantic search beat keyword search?")
    k, s, h = summary["keyword"], summary["semantic"], summary["hybrid"]
    c = st.columns(4)
    c[0].metric("Right article first", f"{s['right_article_first']:.0%}",
                f"{s['right_article_first'] - k['right_article_first']:+.0%} vs keyword")
    c[1].metric("Right article in top 3", f"{s['right_article_in_top3']:.0%}",
                f"{s['right_article_in_top3'] - k['right_article_in_top3']:+.0%} vs keyword")
    c[2].metric("Searches with zero results", s["zero_results"], f"keyword {k['zero_results']}", delta_color="off")
    c[3].metric("Unanswerable questions caught", f"{s['with_cutoff']['no_answer_questions_caught']:.0%}",
                f"keyword {k['with_cutoff']['no_answer_questions_caught']:.0%}", delta_color="off")
    st.warning("The questions and articles were written in the same build session, and the cut-offs were tuned on "
               "the same questions, so these numbers are optimistic. The real test is 500 labelled questions from "
               "real search logs. See the README.")

    st.subheader("Right article first, by how the question was written")
    bt = by_type.set_index("question_type")
    st.bar_chart(bt[["keyword", "semantic", "hybrid"]].rename(columns=LABELS), stack=False)
    st.caption("For 'no_answer' the bar shows the share of questions where search correctly said 'no match'.")
    st.dataframe(by_type, hide_index=True)

    st.subheader("What the customer sees (with the confidence cut-off)")
    rows = []
    for m in LABELS:
        counts = df[f"{m}_outcome"].value_counts()
        rows.append({"Method": LABELS[m], **{OUTCOME_LABELS[o]: int(counts.get(o, 0)) for o in OUTCOME_LABELS}})
    st.dataframe(pd.DataFrame(rows), hide_index=True)

    st.subheader("Business impact (estimate)")
    imp = summary["impact_estimate"]
    a = imp["assumptions"]
    st.markdown(
        f"Assuming **{a['searches_per_month']:,} searches a month**, that **{a['contact_rate_if_failed']:.0%}** of failed "
        f"searches become a support contact, and **£{a['cost_per_contact_gbp']:.2f}** per contact: semantic search avoids "
        f"about **{imp['contacts_avoided_per_month_semantic_vs_keyword']:,} contacts a month**, roughly "
        f"**£{imp['gbp_saved_per_year_semantic_vs_keyword']:,} a year**.")
    st.table(pd.DataFrame({
        "": ["Running cost", "Speed per search", "Setup", "Explainability"],
        "Keyword": ["Free", "Under 1 ms", "Built into most help-centre tools", "Shows which words matched"],
        "Semantic (local model)": ["Free (16 MB model on a normal server)", "About 1 ms",
                                   "Embed every article once; re-embed on edits", "Similarity score only"],
    }))

# ------------------------------------------------------------------ explorer
with tab_q:
    st.header("Every test question")
    c1, c2 = st.columns(2)
    types = c1.multiselect("Question type", sorted(df.question_type.unique()), default=sorted(df.question_type.unique()))
    only_miss = c2.checkbox("Only questions where a method got it wrong", value=True)
    view = df[df.question_type.isin(types)].copy()
    if only_miss:
        view = view[(view[[f"{m}_outcome" for m in LABELS]].isin(["wrong_answer", "handed_off"])).any(axis=1)]
    view["correct article"] = view.gold_faq_id.map(title)
    for m in LABELS:
        view[f"{m} first"] = view[f"{m}_top3"].str.split("|").str[0].map(title).fillna("(no results)")
        view[f"{m} outcome"] = view[f"{m}_outcome"].map(OUTCOME_LABELS)
    st.caption(f"{len(view)} questions")
    st.dataframe(view[["question_id", "question", "question_type", "correct article",
                       "keyword first", "keyword outcome", "semantic first", "semantic outcome", "hybrid outcome"]],
                 hide_index=True, width="stretch")

# ------------------------------------------------------------------ faq
with tab_faq:
    st.header("ShopNest help centre")
    for cat, g in faq.groupby("category", sort=False):
        with st.expander(f"{cat} ({len(g)})"):
            for r in g.itertuples():
                st.markdown(f"**{r.faq_id} · {r.title}**  \n{r.body}")
