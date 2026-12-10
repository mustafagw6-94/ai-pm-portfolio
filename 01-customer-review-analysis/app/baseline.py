"""
Baseline: the way many teams tag reviews today, with keyword rules and star ratings.

Theme: count how many keywords of each theme appear; the theme with most hits
wins (ties go to the theme listed first). No hits: 4-5 stars -> praise,
otherwise the review cannot be tagged ("unclassified").
Sentiment: from the star rating alone. 4-5 positive, 3 mixed, 1-2 negative.

Free, instant and fully explainable, which is exactly why it is the bar
the AI has to beat.
"""
from __future__ import annotations

import re

import pandas as pd

KEYWORDS = {
    "wearable_sync": ["sync", "bluetooth", "garmin", "fitbit", "watch", "wearable", "pair",
                      "apple health", "tracker", "device"],
    "pricing_subscription": ["price", "expensive", "subscription", "paywall", "charged", "billed",
                             "refund", "cancel", "money", "fee", "cost", "worth"],
    "crashes_bugs": ["crash", "freeze", "freezes", "bug", "glitch", "force closing", "error",
                     "won't load", "quits"],
    "workout_content": ["workout", "workouts", "exercise", "program", "programs", "plans",
                        "routine", "routines", "variety", "classes", "trainer", "trainers", "yoga"],
    "usability": ["confusing", "menu", "menus", "navigate", "layout", "redesign", "interface",
                  "button", "font", "find"],
    "battery_performance": ["battery", "drain", "drains", "hot", "slow", "lag", "lags"],
    "account_login": ["login", "log in", "logging me out", "password", "account", "sign in",
                      "signed in", "email"],
    "feature_request": ["wish", "please add", "would love", "offline", "add ", "option to",
                        "download", "export", "feature"],
}


def baseline_theme(text: str, stars: int) -> str:
    t = text.lower()
    hits = {theme: sum(len(re.findall(r"\b" + re.escape(k), t)) for k in kws)
            for theme, kws in KEYWORDS.items()}
    best = max(hits, key=hits.get)  # dict order breaks ties
    if hits[best] > 0:
        return best
    return "praise" if stars >= 4 else "unclassified"


def baseline_sentiment(stars: int) -> str:
    return "positive" if stars >= 4 else "mixed" if stars == 3 else "negative"


def run_baseline(reviews: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame({
        "review_id": reviews["review_id"],
        "base_theme": [baseline_theme(t, s) for t, s in zip(reviews["text"], reviews["stars"])],
        "base_sentiment": [baseline_sentiment(s) for s in reviews["stars"]],
    })
