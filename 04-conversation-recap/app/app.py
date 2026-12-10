"""
Conversation Recap Assistant: Streamlit app.

    streamlit run app/app.py

Works without an API key (uses the saved Claude recaps in output/ai_recaps.csv).
Add a key in the sidebar to recap an edited or new transcript live.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent))
import evaluate  # noqa: E402
from baseline import build_idf, extractive_recap  # noqa: E402
from checker import details, unsupported  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
st.set_page_config(page_title="Conversation Recap Assistant", layout="wide")


@st.cache_data
def load_all():
    summary = evaluate.main()
    res = pd.read_csv(ROOT / "output" / "results.csv", keep_default_na=False)
    calls = pd.read_csv(ROOT / "data" / "calls.csv")
    return (summary, res, calls, pd.read_csv(ROOT / "output" / "by_fact.csv"),
            pd.read_csv(ROOT / "output" / "checker_test.csv"))


summary, res, calls, by_fact, test = load_all()
idf = build_idf(calls.transcript.tolist())

st.sidebar.title("Conversation Recap Assistant")
st.sidebar.caption("Harbour Home Insurance is a fictional insurer. 30 synthetic call transcripts with "
                   f"{summary['key_facts']} planted key facts and {summary['calls_with_a_correction']} mid-call corrections.")
api_key = st.sidebar.text_input("Anthropic API key (optional)", type="password",
                                help="Only needed to recap an edited transcript live.")

tab_try, tab_cmp, tab_chk, tab_x = st.tabs(["Recap a call", "Baseline vs AI", "Fact checker", "Call explorer"])

# ------------------------------------------------------------------ try
with tab_try:
    st.header("Recap a call")
    cid = st.selectbox("Call", calls.call_id, format_func=lambda c: f"{c} · {calls.set_index('call_id').call_type[c].replace('_', ' ')}")
    row = res.set_index("call_id").loc[cid]
    transcript = st.text_area("Transcript (edit it to test)", calls.set_index("call_id").transcript[cid], height=360)
    edited = transcript != calls.set_index("call_id").transcript[cid]
    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Extractive baseline")
        base = extractive_recap(transcript, idf)
        st.text(base)
    with c2:
        st.subheader("Claude")
        ai = row.ai_recap
        if edited:
            if api_key:
                import anthropic
                from ai_recap import recap
                ai = recap(anthropic.Anthropic(api_key=api_key), transcript)
            else:
                ai = None
                st.info("You edited the transcript. Add an API key in the sidebar to get a new Claude recap.")
        if ai:
            st.text(ai)
            bad = unsupported(ai, transcript)
            if bad:
                st.error("Fact checker: not found in the call: " + ", ".join(bad))
            else:
                st.success(f"Fact checker: all {len(details(ai))} numbers, dates and references found in the call.")
    if not edited:
        st.caption(f"Missing from baseline: {row.base_missing or 'nothing'} · Missing from Claude: {row.ai_missing or 'nothing'}")

# ------------------------------------------------------------------ compare
with tab_cmp:
    st.header("Does the AI recap beat copying key lines?")
    b, a = summary["baseline"], summary["ai"]
    c = st.columns(4)
    c[0].metric("Key facts included", f"{a['key_facts_found']:.0%}", f"{a['key_facts_found'] - b['key_facts_found']:+.0%} vs baseline")
    c[1].metric("Recaps with every key fact", f"{a['recaps_with_every_fact']} / {summary['calls']}",
                f"baseline {b['recaps_with_every_fact']}", delta_color="off")
    c[2].metric("Recaps showing old and new values", a["recaps_showing_old_and_new_value"],
                f"baseline {b['recaps_showing_old_and_new_value']}", delta_color="off")
    c[3].metric("Average length (words)", a["avg_words"], f"baseline {b['avg_words']}", delta_color="off")
    st.warning("Claude's saved recaps were written in the same session that wrote the synthetic calls, so the AI "
               "scores are an upper bound. Re-run `python app/ai_recap.py` with an API key for an independent score.")
    st.subheader("Share of calls where each key fact made it into the recap")
    st.bar_chart(by_fact.set_index("fact")[["baseline", "ai"]].rename(columns={"baseline": "Extractive baseline", "ai": "Claude"}),
                 stack=False, horizontal=True, height=700)
    m = summary["monthly_estimate"]
    st.subheader("Monthly estimate")
    st.table(pd.DataFrame({
        "": ["Agent hours writing notes by hand", "Agent hours checking AI recaps", "Claude cost (Opus 5.5)", "Claude cost (Haiku 5.5)"],
        "Value": [f"{m['agent_hours_writing_notes_by_hand']:,}", f"{m['agent_hours_reviewing_ai_recaps']:,}",
                  f"${m['claude_cost_usd']['claude-opus-5-5']}", f"${m['claude_cost_usd']['claude-haiku-5-5']}"],
    }))

# ------------------------------------------------------------------ checker
with tab_chk:
    st.header("Can we catch a hallucination automatically?")
    st.caption("Each of Claude's recaps was broken on purpose in three ways, then run through the fact checker.")
    t = pd.DataFrame(summary["checker_test"]).T.reset_index().rename(columns={"index": "Kind of error"})
    t["Caught"] = t.caught.astype(str) + " of " + t.injected.astype(str)
    st.table(t[["Kind of error", "Caught"]])
    st.markdown("**The blind spot:** a made-up statement with no number or date in it (e.g. *\"Customer asked for the call "
                "to be escalated to a manager\"*) passes the checker every time. That is why agents still confirm each recap.")

# ------------------------------------------------------------------ explorer
with tab_x:
    st.header("Every call")
    st.dataframe(res[["call_id", "call_type", "has_correction", "base_missing", "base_old_and_new", "ai_missing",
                      "ai_outdated_only", "ai_unsupported", "base_recap", "ai_recap"]], hide_index=True, width="stretch")
