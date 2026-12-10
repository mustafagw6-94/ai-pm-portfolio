"""
AI prototype: Claude reads each review and returns a theme, a sentiment and a
short description of the specific issue. Reviews go in batches of 25 to keep
cost down, and the answer is forced into a fixed JSON shape (structured output)
so it can be scored automatically.

Needs Anthropic credentials: run `ant auth login` or set ANTHROPIC_API_KEY.
Without credentials the app uses the saved labels in output/ai_labels.csv.

Run on the whole dataset:  python app/ai_classifier.py
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from taxonomy import SENTIMENTS, THEMES  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
MODEL = "claude-opus-5-5"   # cheaper option to compare: "claude-haiku-5-5"
BATCH_SIZE = 25

SYSTEM_PROMPT = """You label app-store reviews for FitLoop, a fitness app, so a product manager \
can build a roadmap from them.

For every review return:
- theme: the ONE main topic, chosen from the list below.
- sentiment: positive, mixed or negative.
- issue: the specific problem or request in at most 8 words (e.g. "Garmin runs not syncing since 5.2"). \
Use "none" for general praise.

Themes:
{themes}

Rules:
- Pick the theme of the main problem. If a review praises the app and then complains, the complaint wins.
- Judge meaning, not keywords: "my runs don't show up" is wearable_sync even with no mention of sync. \
"my workouts vanish" is about sync or account data, not workout content.
- Sarcasm counts as negative ("Great move, 50% more for the same app" is negative pricing).
- feature_request is only for something the app does not do yet. A broken existing feature is a bug or sync issue.
- sentiment: positive = happy, no complaint; mixed = some praise or a polite request plus a problem; \
negative = mainly unhappy. Ignore the star rating if the text clearly says otherwise.
"""


def _system() -> str:
    themes = "\n".join(f"- {k}: {v}" for k, v in THEMES.items())
    return SYSTEM_PROMPT.format(themes=themes)


SCHEMA = {
    "type": "object",
    "properties": {
        "labels": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "review_id": {"type": "string"},
                    "theme": {"type": "string", "enum": list(THEMES)},
                    "sentiment": {"type": "string", "enum": SENTIMENTS},
                    "issue": {"type": "string"},
                },
                "required": ["review_id", "theme", "sentiment", "issue"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["labels"],
    "additionalProperties": False,
}


def classify_batch(client, reviews: pd.DataFrame, model: str = MODEL) -> tuple[list[dict], dict]:
    """Label one batch of reviews. Returns (labels, token usage)."""
    lines = [f"[{r.review_id}] ({r.stars} stars) {r.text}" for r in reviews.itertuples()]
    response = client.beta.messages.create(
        model=model,
        max_tokens=8000,
        system=_system(),
        output_config={"effort": "low", "format": {"type": "json_schema", "schema": SCHEMA}},
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",   # if a safety check declines, the API retries on a fallback model
        messages=[{"role": "user", "content": "Label these reviews:\n\n" + "\n".join(lines)}],
    )
    if response.stop_reason == "refusal":
        raise RuntimeError("Claude declined this batch; label it by hand.")
    text = next(b.text for b in response.content if b.type == "text")
    usage = {"input_tokens": response.usage.input_tokens, "output_tokens": response.usage.output_tokens}
    return json.loads(text)["labels"], usage


def classify_all(reviews: pd.DataFrame, model: str = MODEL, api_key: str | None = None) -> tuple[pd.DataFrame, dict]:
    import anthropic

    client = anthropic.Anthropic(api_key=api_key) if api_key else anthropic.Anthropic()
    out, totals = [], {"input_tokens": 0, "output_tokens": 0, "seconds": 0.0}
    start = time.time()
    for i in range(0, len(reviews), BATCH_SIZE):
        labels, usage = classify_batch(client, reviews.iloc[i:i + BATCH_SIZE], model)
        out.extend(labels)
        for k in ("input_tokens", "output_tokens"):
            totals[k] += usage[k]
        print(f"  labelled {min(i + BATCH_SIZE, len(reviews))}/{len(reviews)}")
    totals["seconds"] = round(time.time() - start, 1)
    df = pd.DataFrame(out).rename(columns={"theme": "ai_theme", "sentiment": "ai_sentiment", "issue": "ai_issue"})
    return df, totals


if __name__ == "__main__":
    reviews = pd.read_csv(ROOT / "data" / "reviews.csv")
    labels, totals = classify_all(reviews)
    labels.to_csv(ROOT / "output" / "ai_labels.csv", index=False)
    (ROOT / "output" / "ai_run_stats.json").write_text(json.dumps({"model": MODEL, **totals}, indent=2))
    print("Saved output/ai_labels.csv", totals)
