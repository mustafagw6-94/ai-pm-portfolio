"""
Score keyword, semantic and hybrid search against the answer key and write everything in output/.

    python app/evaluate.py

What counts as a good outcome for a customer:
  - the question has an answer and the right article is shown FIRST, or
  - the question has no answer and search says "no good match, contact support".
A wrong article shown with confidence is the worst outcome: the customer reads the wrong
policy, then contacts support anyway (or worse, acts on it).

If wordllama is not installed, this script falls back to the saved results in output/results.csv.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from search import KeywordSearch, SemanticSearch, hybrid_scores, load_wordllama  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output"
METHODS = ["keyword", "semantic", "hybrid"]

# Business assumptions for the impact estimate (stated in the README).
SEARCHES_PER_MONTH = 20_000      # help-centre searches at a mid-size online shop
CONTACT_RATE_IF_FAILED = 0.40    # share of failed searches that turn into a chat or email
COST_PER_CONTACT_GBP = 4.00      # fully loaded cost of one support contact


def load_data():
    faq = pd.read_csv(ROOT / "data" / "faq.csv")
    q = pd.read_csv(ROOT / "data" / "questions.csv").merge(pd.read_csv(ROOT / "data" / "gold_answers.csv"))
    return faq, q


def rank_all(faq: pd.DataFrame, q: pd.DataFrame) -> pd.DataFrame:
    """Run all three methods on every question. Returns one row per question with top-3 ids and top score."""
    kw, sem = KeywordSearch(faq), SemanticSearch(faq, load_wordllama())
    ids = np.array(faq.faq_id)
    rows = []
    for r in q.itertuples():
        k, s = kw.scores(r.question), sem.scores(r.question)
        row = {"question_id": r.question_id}
        for m, sc in zip(METHODS, (k, s, hybrid_scores(k, s))):
            order = np.argsort(-sc, kind="stable")[:3]
            row[f"{m}_top3"] = "|".join(ids[order]) if sc.max() > 0 else ""
            row[f"{m}_score"] = round(float(sc.max()), 4)
        rows.append(row)
    return pd.DataFrame(rows)


def outcome(gold: str, top3: str, score: float, threshold: float) -> str:
    first = top3.split("|")[0] if top3 else ""
    answered = bool(first) and score >= threshold
    if gold == "NONE":
        return "correct_no_match" if not answered else "wrong_answer"
    if not answered:
        return "handed_off"
    return "right_first" if first == gold else "wrong_answer"


GOOD = {"right_first", "correct_no_match"}


def pick_threshold(df: pd.DataFrame, m: str) -> float:
    """The confidence cut-off that gives the most questions a good outcome (ties: lower cut-off)."""
    candidates = sorted(set(df[f"{m}_score"].round(2)) | {0.0})
    best, best_good = 0.0, -1
    for t in candidates:
        good = sum(outcome(g, t3, s, t) in GOOD for g, t3, s in zip(df.gold_faq_id, df[f"{m}_top3"], df[f"{m}_score"]))
        if good > best_good:
            best, best_good = t, good
    return float(best)


def score(df: pd.DataFrame, thresholds: dict) -> tuple[pd.DataFrame, dict, pd.DataFrame]:
    for m in METHODS:
        df[f"{m}_outcome"] = [outcome(g, t3, s, thresholds[m])
                              for g, t3, s in zip(df.gold_faq_id, df[f"{m}_top3"], df[f"{m}_score"])]
        first = df[f"{m}_top3"].fillna("").str.split("|").str[0]
        df[f"{m}_rank1_correct"] = first == df.gold_faq_id
        df[f"{m}_top3_correct"] = [g in str(t3).split("|") for g, t3 in zip(df.gold_faq_id, df[f"{m}_top3"])]

    ins = df[df.gold_faq_id != "NONE"]
    nan = df[df.gold_faq_id == "NONE"]
    summary = {"articles": int(pd.read_csv(ROOT / "data" / "faq.csv").shape[0]),
               "questions": len(df), "questions_with_answer": len(ins), "questions_without_answer": len(nan),
               "thresholds": thresholds}
    for m in METHODS:
        good = df[f"{m}_outcome"].isin(GOOD).mean()
        summary[m] = {
            "right_article_first": round(ins[f"{m}_rank1_correct"].mean(), 3),
            "right_article_in_top3": round(ins[f"{m}_top3_correct"].mean(), 3),
            "zero_results": int((df[f"{m}_top3"].fillna("") == "").sum()),
            "paraphrase_right_first": round(ins[ins.question_type == "paraphrase"][f"{m}_rank1_correct"].mean(), 3),
            "with_cutoff": {
                "good_outcome": round(good, 3),
                "right_first": round((ins[f"{m}_outcome"] == "right_first").mean(), 3),
                "handed_off": round((ins[f"{m}_outcome"] == "handed_off").mean(), 3),
                "wrong_answer_shown": round((ins[f"{m}_outcome"] == "wrong_answer").mean(), 3),
                "no_answer_questions_caught": round((nan[f"{m}_outcome"] == "correct_no_match").mean(), 3),
            },
        }
        failed = 1 - summary[m]["right_article_first"]
        summary[m]["support_contacts_per_month_estimate"] = round(SEARCHES_PER_MONTH * failed * CONTACT_RATE_IF_FAILED)
    saved = summary["keyword"]["support_contacts_per_month_estimate"] - summary["semantic"]["support_contacts_per_month_estimate"]
    summary["impact_estimate"] = {
        "assumptions": {"searches_per_month": SEARCHES_PER_MONTH, "contact_rate_if_failed": CONTACT_RATE_IF_FAILED,
                        "cost_per_contact_gbp": COST_PER_CONTACT_GBP},
        "contacts_avoided_per_month_semantic_vs_keyword": saved,
        "gbp_saved_per_year_semantic_vs_keyword": round(saved * COST_PER_CONTACT_GBP * 12),
    }

    by_type = (ins.groupby("question_type")[[f"{m}_rank1_correct" for m in METHODS]].mean().round(3)
               .rename(columns=lambda c: c.replace("_rank1_correct", "")))
    by_type.loc["no_answer"] = [round((nan[f"{m}_outcome"] == "correct_no_match").mean(), 3) for m in METHODS]
    by_type["questions"] = df.question_type.value_counts()
    by_type = by_type.reindex(["keyword", "short", "typo", "paraphrase", "no_answer"]).reset_index()
    return df, summary, by_type


def main() -> dict:
    faq, q = load_data()
    if load_wordllama() is not None:
        ranked = rank_all(faq, q)
    else:
        print("wordllama not installed: using saved rankings in output/results.csv")
        ranked = pd.read_csv(OUT / "results.csv", keep_default_na=False)[
            ["question_id"] + [f"{m}_{x}" for m in METHODS for x in ("top3", "score")]]
    df = q.merge(ranked, on="question_id")
    thresholds = {m: pick_threshold(df, m) for m in METHODS}
    df, summary, by_type = score(df, thresholds)

    OUT.mkdir(exist_ok=True)
    df.to_csv(OUT / "results.csv", index=False)
    by_type.to_csv(OUT / "by_question_type.csv", index=False)
    wrong = df[~df[[f"{m}_outcome" for m in METHODS]].isin(GOOD).all(axis=1)]
    wrong.to_csv(OUT / "misses.csv", index=False)
    (OUT / "evaluation_summary.json").write_text(json.dumps(summary, indent=2))
    return summary


if __name__ == "__main__":
    s = main()
    print(json.dumps(s, indent=2))
    print(pd.read_csv(OUT / "by_question_type.csv").to_string(index=False))
