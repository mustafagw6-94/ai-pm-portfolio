"""
Score the keyword baseline and Claude against the gold answer key, and build
the roadmap each one would produce.

Run:  python app/evaluate.py
Out:  output/evaluation_summary.json   headline numbers
      output/per_theme.csv             recall and precision per theme
      output/disagreements.csv         every review where a method got it wrong
      output/roadmap_gold.csv / roadmap_baseline.csv / roadmap_ai.csv
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from baseline import run_baseline  # noqa: E402
from roadmap import build_roadmap  # noqa: E402
from taxonomy import THEMES  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]

# Published API prices (USD per million tokens), checked Dec 2026
PRICES = {"claude-opus-5-5": (4.00, 20.00), "claude-haiku-5-5": (0.10, 0.50)}
# Estimated tokens per review with batches of 25: ~18 of the ~450-token
# instructions + ~35 review text in; ~40 out (JSON label + short reasoning)
TOKENS_IN_PER_REVIEW, TOKENS_OUT_PER_REVIEW = 55, 40
MANUAL_SECONDS_PER_REVIEW = 20  # a PM reading and tagging by hand


def load() -> pd.DataFrame:
    reviews = pd.read_csv(ROOT / "data" / "reviews.csv")
    gold = pd.read_csv(ROOT / "data" / "gold_labels.csv")
    ai = pd.read_csv(ROOT / "output" / "ai_labels.csv")
    base = run_baseline(reviews)
    return reviews.merge(gold, on="review_id").merge(base, on="review_id").merge(ai, on="review_id")


def per_theme(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for t in THEMES:
        row = {"theme": t, "gold_count": int((df.gold_theme == t).sum())}
        for m in ("base", "ai"):
            pred = df[f"{m}_theme"]
            tp = int(((pred == t) & (df.gold_theme == t)).sum())
            row[f"{m}_recall"] = round(tp / max(row["gold_count"], 1), 2)
            row[f"{m}_precision"] = round(tp / max(int((pred == t).sum()), 1), 2)
        rows.append(row)
    return pd.DataFrame(rows)


def cost_per_1000(model: str) -> float:
    pin, pout = PRICES[model]
    return round(1000 * (TOKENS_IN_PER_REVIEW * pin + TOKENS_OUT_PER_REVIEW * pout) / 1e6, 2)


def main() -> dict:
    df = load()
    out = ROOT / "output"
    rm = {
        "gold": build_roadmap(df, "gold_theme", "gold_sentiment"),
        "baseline": build_roadmap(df, "base_theme", "base_sentiment"),
        "ai": build_roadmap(df, "ai_theme", "ai_sentiment"),
    }
    for k, r in rm.items():
        r.to_csv(out / f"roadmap_{k}.csv", index=False)

    gold_top3 = list(rm["gold"].theme[:3])
    summary = {"reviews": len(df)}
    for m, name in (("base", "baseline"), ("ai", "ai")):
        top3 = list(rm[name].theme[:3])
        summary[name] = {
            "theme_accuracy": round((df[f"{m}_theme"] == df.gold_theme).mean(), 3),
            "sentiment_accuracy": round((df[f"{m}_sentiment"] == df.gold_sentiment).mean(), 3),
            "negative_reviews_missed": int(((df.gold_sentiment == "negative") & (df[f"{m}_sentiment"] == "positive")).sum()),
            "unclassified": int((df[f"{m}_theme"] == "unclassified").sum()),
            "top3": top3,
            "top3_matches_gold": len(set(top3) & set(gold_top3)),
            "now_bucket_correct": list(rm[name].theme[:2]) == list(rm["gold"].theme[:2]),
        }
    summary["gold_top3"] = gold_top3
    sync = df[df.gold_theme == "wearable_sync"]
    summary["sync_reviews_found"] = {
        "gold": len(sync),
        "baseline": int((sync.base_theme == "wearable_sync").sum()),
        "ai": int((sync.ai_theme == "wearable_sync").sum()),
    }
    summary["cost_usd_per_1000_reviews_estimate"] = {
        "baseline": 0.0,
        "claude-opus-5-5": cost_per_1000("claude-opus-5-5"),
        "claude-haiku-5-5": cost_per_1000("claude-haiku-5-5"),
        "manual_pm_hours": round(1000 * MANUAL_SECONDS_PER_REVIEW / 3600, 1),
    }
    per_theme(df).to_csv(out / "per_theme.csv", index=False)

    wrong = df[(df.base_theme != df.gold_theme) | (df.ai_theme != df.gold_theme)
               | (df.base_sentiment != df.gold_sentiment) | (df.ai_sentiment != df.gold_sentiment)]
    wrong[["review_id", "date", "stars", "text", "gold_theme", "base_theme", "ai_theme",
           "gold_sentiment", "base_sentiment", "ai_sentiment"]].to_csv(out / "disagreements.csv", index=False)
    (out / "evaluation_summary.json").write_text(json.dumps(summary, indent=2))
    return summary


if __name__ == "__main__":
    print(json.dumps(main(), indent=2))
