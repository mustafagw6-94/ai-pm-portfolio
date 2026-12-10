"""
Score the CMS default and Claude's alt text, two ways, and write everything in output/.

    python app/evaluate.py

  1. Accessibility checker (app/checker.py): rules that need no answer key
     (file names, "image of...", too long, repeats the caption, too vague, buttons without an action).
  2. Answer key (data/answer_key.csv): does the alt text mention what is really in the image
     (object, colour, banner text, chart takeaway, button action), and is it empty for decorative images?
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from baseline import run_baseline  # noqa: E402
from checker import issues  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output"

# Published API prices (USD per million tokens), same as project 01
PRICES = {"claude-opus-5-5": (4.00, 20.00), "claude-haiku-5-5": (0.10, 0.50)}
TOKENS_IN_PER_IMAGE, TOKENS_OUT_PER_IMAGE = 1_100, 60   # ~800 for an 800x600 image + prompt and context
IMAGES_PER_MONTH = 1_500        # new product shots, banners and blog images a month
MANUAL_SECONDS_PER_IMAGE = 90   # a content editor writing alt text by hand
REVIEW_SECONDS_PER_IMAGE = 20   # checking an AI draft


def load() -> pd.DataFrame:
    img = pd.read_csv(ROOT / "data" / "images.csv", keep_default_na=False)
    key = pd.read_csv(ROOT / "data" / "answer_key.csv", keep_default_na=False)
    ai = pd.read_csv(OUT / "ai_alt_text.csv", keep_default_na=False)
    return img.merge(key, on="image_id").merge(run_baseline(img), on="image_id").merge(ai, on="image_id")


def key_check(alt: str, must: str, should_be_empty: bool) -> tuple[float, bool, str]:
    """Returns (share of required details mentioned, meets the answer key, what is missing)."""
    alt = alt.strip()
    if should_be_empty:
        ok = alt == ""
        return float(ok), ok, "" if ok else "should be empty (decorative)"
    if alt == "":
        return 0.0, False, "empty, but the image carries information"
    pats = [p for p in must.split(" && ") if p]
    hit = [bool(re.search(p, alt, flags=re.I)) for p in pats]
    missing = ", ".join(p.split("|")[0].lstrip("^") for p, h in zip(pats, hit) if not h)
    return sum(hit) / len(pats), all(hit), missing


def cost_per_1000(model: str) -> float:
    pin, pout = PRICES[model]
    return round(1000 * (TOKENS_IN_PER_IMAGE * pin + TOKENS_OUT_PER_IMAGE * pout) / 1e6, 2)


def main() -> dict:
    df = load()
    for m in ("base", "ai"):
        alt = df[f"{m}_alt"]
        df[f"{m}_issues"] = ["; ".join(issues(a, k, p, c)) for a, k, p, c in
                             zip(alt, df.kind, df.page, df.caption_next_to_image)]
        chk = [key_check(a, mm, e) for a, mm, e in zip(alt, df.must_mention, df.should_be_empty)]
        df[f"{m}_detail_share"] = [round(c[0], 2) for c in chk]
        df[f"{m}_meets_key"] = [c[1] for c in chk]
        df[f"{m}_missing"] = [c[2] for c in chk]
        df[f"{m}_good"] = df[f"{m}_meets_key"] & (df[f"{m}_issues"] == "")

    summary = {"images": len(df), "by_kind": df.kind.value_counts().to_dict()}
    for m, name in (("base", "baseline"), ("ai", "ai")):
        summary[name] = {
            "passes_checker": int((df[f"{m}_issues"] == "").sum()),
            "meets_answer_key": int(df[f"{m}_meets_key"].sum()),
            "good_alt_text": int(df[f"{m}_good"].sum()),
            "required_details_mentioned": round(df[df.kind != "decorative"][f"{m}_detail_share"].mean(), 3),
            "checker_issues": pd.Series([i for s in df[f"{m}_issues"] for i in s.split("; ") if i]).value_counts().to_dict(),
            "good_by_kind": df.groupby("kind")[f"{m}_good"].sum().astype(int).to_dict(),
        }
    # Blind-spot test: give each of Claude's product descriptions the wrong colour. Does the checker notice?
    swaps = {"teal": "red", "mustard": "purple", "grey": "green", "white": "orange", "navy": "brown", "pink": "black",
             "blue": "pink", "cream": "black", "oak": "metal"}
    tests = []
    for r in df[df.kind == "product"].itertuples():
        bad = r.ai_alt
        for k, v in swaps.items():
            if re.search(rf"\b{k}\b", bad, flags=re.I):
                bad = re.sub(rf"\b{k}\b", v, bad, count=1, flags=re.I)
                break
        tests.append({"image_id": r.image_id, "wrong_alt": bad,
                      "checker_flags_it": bool(issues(bad, r.kind, r.page, r.caption_next_to_image)),
                      "answer_key_flags_it": not key_check(bad, r.must_mention, False)[1]})
    t = pd.DataFrame(tests)
    summary["wrong_colour_test"] = {"planted": len(t), "caught_by_checker": int(t.checker_flags_it.sum()),
                                    "caught_by_answer_key": int(t.answer_key_flags_it.sum())}
    manual_h = IMAGES_PER_MONTH * MANUAL_SECONDS_PER_IMAGE / 3600
    review_h = IMAGES_PER_MONTH * REVIEW_SECONDS_PER_IMAGE / 3600
    summary["monthly_estimate"] = {
        "images": IMAGES_PER_MONTH, "editor_hours_by_hand": round(manual_h, 1), "editor_hours_reviewing_ai": round(review_h, 1),
        "claude_cost_usd": {m: round(cost_per_1000(m) * IMAGES_PER_MONTH / 1000, 2) for m in PRICES}}
    summary["cost_usd_per_1000_images"] = {m: cost_per_1000(m) for m in PRICES}

    OUT.mkdir(exist_ok=True)
    df.drop(columns=["must_mention"]).to_csv(OUT / "results.csv", index=False)
    t.to_csv(OUT / "wrong_colour_test.csv", index=False)
    (OUT / "evaluation_summary.json").write_text(json.dumps(summary, indent=2))
    return summary


if __name__ == "__main__":
    print(json.dumps(main(), indent=2))
