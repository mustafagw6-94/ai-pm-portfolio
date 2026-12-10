"""
Score the spam rules and the AI model on one day of reviews, at different moderator capacities.

    python app/evaluate.py

If wordllama is not installed, this script uses the saved AI scores in output/results.csv.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from baseline import run_baseline  # noqa: E402
from model import SpamModel, load_wordllama  # noqa: E402
from queue_policy import AUTO_REMOVE_AT, CAPACITY, assign, outcomes  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output"
CAPACITIES = [0, 50, 100, 150, 200, 300, 450, 600]
SECONDS_PER_MODERATED_REVIEW = 45


def load():
    hist = pd.read_csv(ROOT / "data" / "history_reviews.csv")
    today = pd.read_csv(ROOT / "data" / "today_reviews.csv").merge(
        pd.read_csv(ROOT / "data" / "gold_labels.csv", keep_default_na=False), on="review_id")
    return hist, today


def ai_scores(hist, today) -> np.ndarray:
    if load_wordllama() is not None:
        return SpamModel(hist).predict(today)
    print("wordllama not installed: using saved AI scores in output/results.csv")
    return pd.read_csv(OUT / "results.csv").set_index("review_id").loc[today.review_id, "ai_spam_probability"].to_numpy()


def main() -> dict:
    hist, df = load()
    df = df.merge(run_baseline(df), on="review_id")
    df["ai_spam_probability"] = np.round(ai_scores(hist, df), 4)
    # Baseline ranking: more rules fired = riskier; ties broken by newer account first
    base_risk = df.base_score.to_numpy() + 1 / (2 + df.account_age_days.to_numpy())
    ai_risk = df.ai_spam_probability.to_numpy()
    base_auto = df.base_auto_remove.to_numpy(bool)
    ai_auto = ai_risk >= AUTO_REMOVE_AT
    combo_auto = ai_auto | base_auto     # recommended: AI, plus the old "adverts are never allowed" rules

    rows = []
    for c in CAPACITIES:
        for name, risk, auto in (("rules", base_risk, base_auto), ("ai", ai_risk, ai_auto),
                                 ("ai_plus_advert_rules", ai_risk, combo_auto)):
            rows.append({"capacity": c, "method": name, **outcomes(assign(risk, auto, c), df.is_spam)})
    cap = pd.DataFrame(rows)

    df["base_action"] = assign(base_risk, base_auto, CAPACITY)
    df["ai_action"] = assign(ai_risk, ai_auto, CAPACITY)
    df["combo_action"] = assign(ai_risk, combo_auto, CAPACITY)

    n_spam = int(df.is_spam.sum())
    summary = {"history_reviews": len(hist), "reviews_today": len(df), "spam_today": n_spam,
               "moderator_capacity_per_day": CAPACITY, "ai_auto_remove_at": AUTO_REMOVE_AT}
    for name, col in (("rules", "base_action"), ("ai", "ai_action"), ("ai_plus_advert_rules", "combo_action")):
        o = outcomes(df[col].to_numpy(), df.is_spam)
        o["spam_stopped_share"] = round((o["spam_removed_automatically"] + o["spam_caught_by_moderators"]) / n_spam, 3)
        o["moderator_time_used_on_spam"] = round(o["spam_caught_by_moderators"] / max(o["reviews_moderated"], 1), 3)
        summary[name] = o
    # Capacity needed to stop 95% of spam
    for name, risk, auto in (("rules", base_risk, base_auto), ("ai", ai_risk, ai_auto),
                             ("ai_plus_advert_rules", ai_risk, combo_auto)):
        need = None
        for c in range(0, len(df) + 1, 10):
            o = outcomes(assign(risk, auto, c), df.is_spam)
            if o["spam_published"] <= 0.05 * n_spam:
                need = c
                break
        summary[name]["capacity_needed_to_stop_95pct_of_spam"] = need
        summary[name]["moderator_hours_for_that"] = round(need * SECONDS_PER_MODERATED_REVIEW / 3600, 1) if need is not None else None

    # Spam published by kind, and by seen / new wording
    for name, col in (("rules", "base_action"), ("ai", "ai_action"), ("ai_plus_advert_rules", "combo_action")):
        sp = df[df.is_spam]
        summary[name]["spam_published_by_kind"] = sp.groupby("spam_kind")[col].apply(lambda s: int((s == "publish").sum())).to_dict()
        summary[name]["spam_published_by_wording"] = sp.groupby("phrasing")[col].apply(
            lambda s: f"{int((s == 'publish').sum())} of {len(s)}").to_dict()
        hard = df[df.hard_case]
        summary[name]["hard_genuine_removed_or_queued"] = f"{int((hard[col] != 'publish').sum())} of {len(hard)}"

    # Auto-remove dial for the AI
    dial = []
    for t in (0.5, 0.7, 0.8, 0.9, 0.95, 0.98, 0.99):
        s = ai_risk >= t
        dial.append({"auto_remove_at": t, "removed": int(s.sum()), "spam_removed": int((s & df.is_spam).sum()),
                     "genuine_removed": int((s & ~df.is_spam).sum())})
    summary["auto_remove_dial"] = dial

    OUT.mkdir(exist_ok=True)
    df.to_csv(OUT / "results.csv", index=False)
    cap.to_csv(OUT / "capacity_tradeoff.csv", index=False)
    pd.DataFrame(dial).to_csv(OUT / "auto_remove_dial.csv", index=False)
    wrong = df[(df.is_spam & ((df.base_action == "publish") | (df.ai_action == "publish")))
               | (~df.is_spam & ((df.base_action == "remove") | (df.ai_action == "remove")))]
    wrong.to_csv(OUT / "mistakes.csv", index=False)
    (OUT / "evaluation_summary.json").write_text(json.dumps(summary, indent=2))
    return summary


if __name__ == "__main__":
    print(json.dumps(main(), indent=2))
