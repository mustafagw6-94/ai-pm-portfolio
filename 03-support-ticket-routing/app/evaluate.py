"""
Score the keyword rules and the AI router against the answer key and write everything in output/.

    python app/evaluate.py

Outcomes for each ticket:
  right_team   sent straight to the correct team
  triage       sent to the shared inbox, where a person sorts it (slower, but safe)
  wrong_team   sent to the wrong team, which has to notice and pass it on (the costly failure)
And separately: did a ticket that needs a senior person now get flagged?

If wordllama is not installed, this script uses the saved AI predictions in output/results.csv.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from baseline import run_baseline  # noqa: E402
from router import CONFIDENT_AT, ESCALATE_AT, AIRouter, apply_policy, load_wordllama  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output"

# Business assumptions for the impact estimate (stated in the README).
TICKETS_PER_MONTH = 12_000
TRIAGE_MINUTES = 1.5          # a person reading and sorting one ticket in the shared inbox
WRONG_TEAM_MINUTES = 5.0      # agent time lost when a ticket lands on the wrong team and is passed on
WRONG_TEAM_DELAY_HOURS = 6.0  # extra wait for the customer when that happens
AGENT_COST_PER_HOUR_GBP = 22.0


def load() -> tuple[pd.DataFrame, pd.DataFrame]:
    hist = pd.read_csv(ROOT / "data" / "history_tickets.csv")
    new = pd.read_csv(ROOT / "data" / "new_tickets.csv").merge(pd.read_csv(ROOT / "data" / "gold_labels.csv"))
    return hist, new.fillna({"escalation_reason": ""})


def predict(hist: pd.DataFrame, new: pd.DataFrame) -> pd.DataFrame:
    if load_wordllama() is not None:
        return AIRouter(hist).predict(new.text.tolist()).assign(ticket_id=new.ticket_id.values)
    print("wordllama not installed: using saved AI predictions in output/results.csv")
    return pd.read_csv(OUT / "results.csv")[["ticket_id", "ai_top_queue", "ai_confidence", "ai_escalation_score"]]


def outcome(gold: str, sent: str) -> str:
    return "triage" if sent == "triage" else "right_team" if sent == gold else "wrong_team"


def metrics(df: pd.DataFrame, queue_col: str, human_col: str) -> dict:
    out = df.apply(lambda r: outcome(r.gold_queue, r[queue_col]), axis=1)
    esc = df.gold_needs_human
    flagged = df[human_col]
    triage_share, wrong_share = (out == "triage").mean(), (out == "wrong_team").mean()
    minutes = TICKETS_PER_MONTH * (triage_share * TRIAGE_MINUTES + wrong_share * WRONG_TEAM_MINUTES)
    return {
        "right_team": round((out == "right_team").mean(), 3),
        "sent_to_triage": round(triage_share, 3),
        "wrong_team": round(wrong_share, 3),
        "escalations_caught": int((flagged & esc).sum()),
        "escalations_total": int(esc.sum()),
        "escalations_missed": int((~flagged & esc).sum()),
        "false_alarms": int((flagged & ~esc).sum()),
        "monthly_estimate": {
            "tickets_sorted_by_hand": round(TICKETS_PER_MONTH * triage_share),
            "tickets_sent_to_wrong_team": round(TICKETS_PER_MONTH * wrong_share),
            "agent_hours_on_sorting_and_rerouting": round(minutes / 60),
            "cost_gbp": round(minutes / 60 * AGENT_COST_PER_HOUR_GBP),
        },
    }


def tradeoff(df: pd.DataFrame) -> pd.DataFrame:
    """What happens at every confidence cut-off: the PM's dial between automation and safety."""
    rows = []
    for t in np.round(np.arange(0.0, 0.95, 0.05), 2):
        sent = np.where(df.ai_confidence >= t, df.ai_top_queue, "triage")
        o = pd.Series([outcome(g, s) for g, s in zip(df.gold_queue, sent)])
        rows.append({"confidence_cutoff": t, "auto_routed": round((o != "triage").mean(), 3),
                     "right_team": round((o == "right_team").mean(), 3),
                     "wrong_team": round((o == "wrong_team").mean(), 3),
                     "sent_to_triage": round((o == "triage").mean(), 3),
                     "accuracy_of_auto_routed": round((o == "right_team").sum() / max((o != "triage").sum(), 1), 3)})
    return pd.DataFrame(rows)


def main() -> dict:
    hist, df = load()
    df = df.merge(run_baseline(df), on="ticket_id").merge(predict(hist, df), on="ticket_id")
    pol = [apply_policy(q, c, e) for q, c, e in zip(df.ai_top_queue, df.ai_confidence, df.ai_escalation_score)]
    df["ai_queue"] = [p[0] for p in pol]
    df["ai_needs_human"] = [bool(p[1]) for p in pol]
    # Recommended design: AI flag OR the old alarm words (a second safety net)
    df["combo_needs_human"] = df.ai_needs_human | df.base_needs_human
    df["base_outcome"] = [outcome(g, s) for g, s in zip(df.gold_queue, df.base_queue)]
    df["ai_outcome"] = [outcome(g, s) for g, s in zip(df.gold_queue, df.ai_queue)]

    base, ai = metrics(df, "base_queue", "base_needs_human"), metrics(df, "ai_queue", "ai_needs_human")
    combo = df.combo_needs_human
    summary = {
        "history_tickets": len(hist), "new_tickets": len(df),
        "cutoffs": {"confident_at": CONFIDENT_AT, "escalate_at": ESCALATE_AT},
        "baseline": base, "ai": ai,
        "ai_right_team_top_guess": round((df.ai_top_queue == df.gold_queue).mean(), 3),
        "right_team_by_phrasing": {
            p: {"baseline": round((g.base_queue == g.gold_queue).mean(), 3),
                "ai_top_guess": round((g.ai_top_queue == g.gold_queue).mean(), 3), "tickets": len(g)}
            for p, g in df.groupby("phrasing")},
        "escalation_ai_plus_alarm_words": {
            "caught": int((combo & df.gold_needs_human).sum()),
            "missed": int((~combo & df.gold_needs_human).sum()),
            "false_alarms": int((combo & ~df.gold_needs_human).sum())},
        "assumptions": {"tickets_per_month": TICKETS_PER_MONTH, "triage_minutes": TRIAGE_MINUTES,
                        "wrong_team_minutes": WRONG_TEAM_MINUTES, "wrong_team_delay_hours": WRONG_TEAM_DELAY_HOURS,
                        "agent_cost_per_hour_gbp": AGENT_COST_PER_HOUR_GBP},
    }
    esc = df[df.gold_needs_human]
    summary["escalations_caught_by_reason"] = {
        r: {"total": len(g), "baseline": int(g.base_needs_human.sum()), "ai": int(g.ai_needs_human.sum()),
            "ai_plus_alarm_words": int(g.combo_needs_human.sum())}
        for r, g in esc.groupby("escalation_reason")}

    by_case = df.groupby("case_type").agg(
        tickets=("ticket_id", "count"),
        baseline_right_team=("base_outcome", lambda s: round((s == "right_team").mean(), 3)),
        ai_right_team=("ai_outcome", lambda s: round((s == "right_team").mean(), 3)),
        ai_sent_to_triage=("ai_outcome", lambda s: round((s == "triage").mean(), 3)),
        ai_wrong_team=("ai_outcome", lambda s: round((s == "wrong_team").mean(), 3)),
    ).reset_index()

    OUT.mkdir(exist_ok=True)
    df.to_csv(OUT / "results.csv", index=False)
    by_case.to_csv(OUT / "by_case_type.csv", index=False)
    tradeoff(df).to_csv(OUT / "cutoff_tradeoff.csv", index=False)
    misses = df[(df.base_outcome != "right_team") | (df.ai_outcome != "right_team")
                | (df.base_needs_human != df.gold_needs_human) | (df.ai_needs_human != df.gold_needs_human)]
    misses[["ticket_id", "text", "case_type", "phrasing", "gold_queue", "base_queue", "ai_queue", "ai_confidence",
            "gold_needs_human", "base_needs_human", "ai_needs_human", "ai_escalation_score"]].to_csv(OUT / "misses.csv", index=False)
    (OUT / "evaluation_summary.json").write_text(json.dumps(summary, indent=2))
    return summary


if __name__ == "__main__":
    print(json.dumps(main(), indent=2))
