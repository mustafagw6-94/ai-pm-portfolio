"""
Score the extractive baseline and Claude's recaps against the answer key, and test
the automatic fact checker. Writes everything in output/.

    python app/evaluate.py

Three questions, one per column of the README table:
  accuracy       does the recap contain each key fact, with the FINAL value?
  missing        which key facts are left out?
  hallucination  does it state a detail that is not in the call (made up), or
                 a value that was changed during the call (outdated)?
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from baseline import run_baseline  # noqa: E402
from checker import unsupported  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output"

# Published API prices (USD per million tokens), same as project 01
PRICES = {"claude-opus-5-5": (4.00, 20.00), "claude-haiku-5-5": (0.10, 0.50)}
TOKENS_IN_PER_CALL, TOKENS_OUT_PER_CALL = 650, 110   # prompt + transcript in; recap out
CALLS_PER_MONTH = 30_000
MANUAL_NOTE_SECONDS = 150    # an agent typing notes after a call
REVIEW_NOTE_SECONDS = 30     # an agent reading and confirming an AI recap
AGENT_COST_PER_HOUR_GBP = 22.0
METHODS = {"base": "base_recap", "ai": "ai_recap"}


def load() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    calls = pd.read_csv(ROOT / "data" / "calls.csv")
    calls = calls.merge(run_baseline(calls), on="call_id").merge(pd.read_csv(OUT / "ai_recaps.csv"), on="call_id")
    return calls, pd.read_csv(ROOT / "data" / "key_facts.csv"), pd.read_csv(ROOT / "data" / "outdated.csv")


def has(pattern: str, text: str) -> bool:
    return re.search(pattern, text, flags=re.I | re.S) is not None


def score(calls, facts, outdated) -> tuple[pd.DataFrame, pd.DataFrame]:
    rows, fact_rows = [], []
    for c in calls.itertuples():
        f = facts[facts.call_id == c.call_id]
        o = outdated[outdated.call_id == c.call_id]
        row = {"call_id": c.call_id, "call_type": c.call_type, "has_correction": c.has_correction}
        for m, col in METHODS.items():
            text = getattr(c, col)
            hits = [has(p, text) for p in f.pattern]
            for (name, _), h in zip(f[["fact", "pattern"]].values, hits):
                fact_rows.append({"call_id": c.call_id, "method": m, "fact": name, "found": h})
            found = dict(zip(f.fact, hits))
            stale = [n for n, p in o[["fact", "outdated_pattern"]].values if has(p, text)]
            # Old value with no final value = wrong. Old and final both present = the reader has to work it out.
            wrong = [n for n in stale if not found.get(n, False)]
            both = [n for n in stale if found.get(n, False)]
            unsup = unsupported(text, c.transcript)
            row.update({
                f"{m}_facts_found": sum(hits), "facts_total": len(hits),
                f"{m}_missing": "; ".join(n for n, h in zip(f.fact, hits) if not h),
                f"{m}_outdated_only": "; ".join(wrong),
                f"{m}_old_and_new": "; ".join(both),
                f"{m}_unsupported": "; ".join(unsup),
                f"{m}_words": len(text.split()),
            })
        rows.append(row)
    return pd.DataFrame(rows), pd.DataFrame(fact_rows)


def inject(recap: str, transcript: str) -> list[tuple[str, str]]:
    """Make three broken copies of a good recap, one per kind of hallucination."""
    out = []
    m = re.search(r"£(\d+)(?=[^\d,.]|\.\D|$)", recap)
    if m:
        wrong = int(m.group(1)) + 25
        out.append(("changed amount", recap.replace(m.group(0), f"£{wrong}", 1)))
    day = next(d for d in ["4 December", "29 November", "16 December"] if d not in transcript)
    out.append(("invented date", recap + f" Manager callback booked for {day}."))
    out.append(("invented statement (no numbers)", recap + " Customer asked for the call to be escalated to a manager."))
    return out


def checker_test(calls) -> pd.DataFrame:
    rows = []
    for c in calls.itertuples():
        for kind, broken in inject(c.ai_recap, c.transcript):
            rows.append({"call_id": c.call_id, "error_type": kind,
                         "caught": bool(unsupported(broken, c.transcript))})
    return pd.DataFrame(rows)


def cost_per_1000(model: str) -> float:
    pin, pout = PRICES[model]
    return round(1000 * (TOKENS_IN_PER_CALL * pin + TOKENS_OUT_PER_CALL * pout) / 1e6, 2)


def main() -> dict:
    calls, facts, outdated = load()
    res, fact_rows = score(calls, facts, outdated)
    test = checker_test(calls)
    total_facts = int(res.facts_total.sum())
    corr = res[res.has_correction]
    summary = {"calls": len(res), "key_facts": total_facts, "calls_with_a_correction": len(corr)}
    for m, name in (("base", "baseline"), ("ai", "ai")):
        summary[name] = {
            "key_facts_found": round(res[f"{m}_facts_found"].sum() / total_facts, 3),
            "recaps_with_every_fact": int((res[f"{m}_facts_found"] == res.facts_total).sum()),
            "facts_missing": int(total_facts - res[f"{m}_facts_found"].sum()),
            "recaps_stating_only_an_outdated_value": int((res[f"{m}_outdated_only"] != "").sum()),
            "recaps_showing_old_and_new_value": int((res[f"{m}_old_and_new"] != "").sum()),
            "recaps_with_unsupported_detail": int((res[f"{m}_unsupported"] != "").sum()),
            "avg_words": round(res[f"{m}_words"].mean(), 1),
        }
    summary["checker_test"] = {k: {"injected": len(g), "caught": int(g.caught.sum())}
                               for k, g in test.groupby("error_type")}
    summary["checker_false_alarms_on_ai_recaps"] = int((res.ai_unsupported != "").sum())
    manual_h = CALLS_PER_MONTH * MANUAL_NOTE_SECONDS / 3600
    review_h = CALLS_PER_MONTH * REVIEW_NOTE_SECONDS / 3600
    summary["monthly_estimate"] = {
        "calls": CALLS_PER_MONTH,
        "agent_hours_writing_notes_by_hand": round(manual_h),
        "agent_hours_reviewing_ai_recaps": round(review_h),
        "gbp_saved": round((manual_h - review_h) * AGENT_COST_PER_HOUR_GBP),
        "claude_cost_usd": {m: round(cost_per_1000(m) * CALLS_PER_MONTH / 1000) for m in PRICES},
    }
    summary["cost_usd_per_1000_calls"] = {m: cost_per_1000(m) for m in PRICES}

    by_fact = (fact_rows.groupby(["fact", "method"]).found.mean().unstack().round(2)
               .rename(columns={"base": "baseline", "ai": "ai"}).reset_index())
    OUT.mkdir(exist_ok=True)
    calls[["call_id", "call_type", "base_recap", "ai_recap"]].merge(res, on=["call_id", "call_type"]).to_csv(
        OUT / "results.csv", index=False)
    by_fact.to_csv(OUT / "by_fact.csv", index=False)
    test.to_csv(OUT / "checker_test.csv", index=False)
    (OUT / "evaluation_summary.json").write_text(json.dumps(summary, indent=2))
    return summary


if __name__ == "__main__":
    print(json.dumps(main(), indent=2))
