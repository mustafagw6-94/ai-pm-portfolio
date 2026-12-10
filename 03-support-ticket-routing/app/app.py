"""
Support Ticket Routing: Streamlit app.

    streamlit run app/app.py

Needs no API key and no internet. The AI router uses WordLlama (16 MB), which ships inside
the `wordllama` pip package. If it is missing, the comparison tabs still work from the saved
results in output/, and "Try a ticket" shows the keyword rules only.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent))
import evaluate  # noqa: E402
from baseline import baseline_needs_human, baseline_queue  # noqa: E402
from router import CONFIDENT_AT, ESCALATE_AT, AIRouter, apply_policy, load_wordllama  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
st.set_page_config(page_title="Support Ticket Routing", layout="wide")

QUEUE_NAMES = {"billing": "Billing", "tech_support": "Tech support", "account": "Account",
               "cancellations": "Cancellations", "orders_install": "Orders & installs",
               "triage": "Triage (a person sorts it)"}
OUTCOME_NAMES = {"right_team": "Right team", "triage": "Sent to triage", "wrong_team": "Wrong team"}
name = lambda q: QUEUE_NAMES.get(q, q)  # noqa: E731


@st.cache_data
def load_results():
    summary = evaluate.main()
    df = pd.read_csv(ROOT / "output" / "results.csv", keep_default_na=False)
    return summary, df, pd.read_csv(ROOT / "output" / "by_case_type.csv"), pd.read_csv(ROOT / "output" / "cutoff_tradeoff.csv")


@st.cache_resource
def load_router():
    model = load_wordllama()
    return AIRouter(pd.read_csv(ROOT / "data" / "history_tickets.csv"), model) if model else None


summary, df, by_case, trade = load_results()
router = load_router()
b, a = summary["baseline"], summary["ai"]

st.sidebar.title("Support Ticket Routing")
st.sidebar.caption(f"Kitewire is a fictional broadband provider. The AI learned from {summary['history_tickets']} "
                   f"past tickets and is tested on {summary['new_tickets']} new synthetic tickets with planted answers.")
if router is None:
    st.sidebar.warning("wordllama is not installed, so 'Try a ticket' shows the keyword rules only. "
                       "Run `pip install -r requirements.txt`.")

tab_try, tab_cmp, tab_dial, tab_esc, tab_x = st.tabs(
    ["Try a ticket", "Rules vs AI", "Automation dial", "Needs a human?", "Ticket explorer"])

# ------------------------------------------------------------------ try
with tab_try:
    st.header("Where would this ticket go?")
    text = st.text_area("Type or paste a customer message",
                        "The little box in the hall is blinking orange and my mum's care alarm needs the internet.")
    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Keyword rules")
        st.markdown(f"**Team:** {name(baseline_queue(text))}")
        st.markdown(f"**Needs a human now:** {'Yes' if baseline_needs_human(text) else 'No'}")
    with c2:
        st.subheader("AI router")
        if router is None:
            st.info("Install wordllama to see the AI's answer.")
        else:
            p = router.predict([text]).iloc[0]
            q, h = apply_policy(p.ai_top_queue, p.ai_confidence, p.ai_escalation_score)
            st.markdown(f"**Team:** {name(q)}  \nTop guess {name(p.ai_top_queue)} at {p.ai_confidence:.0%} confidence "
                        f"(auto-routes at {CONFIDENT_AT:.0%} or more)")
            st.markdown(f"**Needs a human now:** {'Yes' if h else 'No'}  \nEscalation score {p.ai_escalation_score:.0%} "
                        f"(flags at {ESCALATE_AT:.0%} or more)")

# ------------------------------------------------------------------ compare
with tab_cmp:
    st.header("Does the AI beat the keyword rules?")
    c = st.columns(4)
    c[0].metric("Right team first time", f"{a['right_team']:.0%}", f"{a['right_team'] - b['right_team']:+.0%} vs rules")
    c[1].metric("Sent to the wrong team", f"{a['wrong_team']:.0%}", f"{a['wrong_team'] - b['wrong_team']:+.0%} vs rules",
                delta_color="inverse")
    c[2].metric("Sorted by hand (triage)", f"{a['sent_to_triage']:.0%}", f"{a['sent_to_triage'] - b['sent_to_triage']:+.0%} vs rules",
                delta_color="inverse")
    c[3].metric("Agent hours a month on sorting", a["monthly_estimate"]["agent_hours_on_sorting_and_rerouting"],
                f"rules: {b['monthly_estimate']['agent_hours_on_sorting_and_rerouting']}", delta_color="off")
    ph = summary["right_team_by_phrasing"]
    st.warning(f"Synthetic data from one author, so treat the AI numbers as a best case. On wording the AI had never "
               f"seen, its top guess was right {ph['new_phrasing']['ai_top_guess']:.0%} of the time "
               f"(rules: {ph['new_phrasing']['baseline']:.0%}). That is the more realistic number.")
    st.subheader("Right team first time, by kind of ticket")
    st.bar_chart(by_case.set_index("case_type")[["baseline_right_team", "ai_right_team"]]
                 .rename(columns={"baseline_right_team": "Keyword rules", "ai_right_team": "AI router"}), stack=False)
    st.dataframe(by_case, hide_index=True)

# ------------------------------------------------------------------ dial
with tab_dial:
    st.header("How much should the AI route on its own?")
    st.caption("Below the confidence cut-off a ticket goes to triage, where a person sorts it. Higher cut-off = "
               "fewer wrong teams but more hand sorting. This is a product decision.")
    t = st.select_slider("Confidence cut-off", options=list(trade.confidence_cutoff), value=CONFIDENT_AT)
    row = trade[trade.confidence_cutoff == t].iloc[0]
    c = st.columns(3)
    c[0].metric("Routed automatically", f"{row.auto_routed:.0%}")
    c[1].metric("Wrong team", f"{row.wrong_team:.1%}")
    c[2].metric("Sorted by hand", f"{row.sent_to_triage:.0%}")
    st.line_chart(trade.set_index("confidence_cutoff")[["right_team", "wrong_team", "sent_to_triage"]])

# ------------------------------------------------------------------ escalation
with tab_esc:
    st.header("Does it spot when a senior person must step in?")
    e = summary["escalation_ai_plus_alarm_words"]
    c = st.columns(3)
    c[0].metric("Keyword alarm words", f"{b['escalations_caught']} of {b['escalations_total']}", f"{b['false_alarms']} false alarms", delta_color="off")
    c[1].metric("AI", f"{a['escalations_caught']} of {a['escalations_total']}", f"{a['false_alarms']} false alarms", delta_color="off")
    c[2].metric("AI + alarm words", f"{e['caught']} of {a['escalations_total']}", f"{e['false_alarms']} false alarms", delta_color="off")
    st.table(pd.DataFrame(summary["escalations_caught_by_reason"]).T)
    st.subheader("Missed escalations")
    st.dataframe(df[(df.gold_needs_human.astype(str) == "True") & (df.combo_needs_human.astype(str) == "False")]
                 [["ticket_id", "text", "escalation_reason", "ai_escalation_score"]], hide_index=True, width="stretch")

# ------------------------------------------------------------------ explorer
with tab_x:
    st.header("Every ticket")
    only = st.checkbox("Only tickets where at least one method went wrong", value=True)
    view = df if not only else df[(df.base_outcome != "right_team") | (df.ai_outcome != "right_team")]
    st.caption(f"{len(view)} tickets")
    st.dataframe(view[["ticket_id", "text", "case_type", "phrasing", "gold_queue", "base_queue", "ai_queue",
                       "ai_confidence", "gold_needs_human", "ai_needs_human"]], hide_index=True, width="stretch")
