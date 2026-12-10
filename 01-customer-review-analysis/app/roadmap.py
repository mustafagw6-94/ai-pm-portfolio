"""
Turn labelled reviews into a ranked roadmap. The same scoring runs on the gold
labels, the baseline labels and Claude's labels, so we can see whether each
method would have led the PM to the right priorities.

Priority score per theme (praise and unclassified excluded):
    recent mentions   reviews in the last 8 weeks
  x pain              1.0 for each negative review, 0.5 for each mixed, averaged
  x trend             last-8-week rate / previous-18-week rate, clipped to 0.5..3

Top 2 themes -> Now, next 2 -> Next, rest -> Later.
"""
from __future__ import annotations

import pandas as pd

RECENT_START = pd.Timestamp("2026-10-06")   # the v5.2 release; last 8 weeks of data
DATA_END = pd.Timestamp("2026-11-30")
HISTORY_START = pd.Timestamp("2026-06-01")
PAIN = {"negative": 1.0, "mixed": 0.5, "positive": 0.0}


def build_roadmap(df: pd.DataFrame, theme_col: str, sent_col: str) -> pd.DataFrame:
    d = df[~df[theme_col].isin(["praise", "unclassified"])].copy()
    d["date"] = pd.to_datetime(d["date"])
    recent_weeks = (DATA_END - RECENT_START).days / 7
    prior_weeks = (RECENT_START - HISTORY_START).days / 7
    rows = []
    for theme, g in d.groupby(theme_col):
        recent = g[g["date"] >= RECENT_START]
        prior = g[g["date"] < RECENT_START]
        recent_rate = len(recent) / recent_weeks
        prior_rate = max(len(prior), 1) / prior_weeks
        trend = min(max(recent_rate / prior_rate, 0.5), 3.0)
        pain = g[sent_col].map(PAIN).mean()
        rows.append({
            "theme": theme,
            "total_mentions": len(g),
            "recent_mentions": len(recent),
            "trend_x": round(trend, 2),
            "pain": round(pain, 2),
            "priority_score": round(len(recent) * pain * trend, 1),
        })
    r = pd.DataFrame(rows).sort_values("priority_score", ascending=False).reset_index(drop=True)
    r["rank"] = r.index + 1
    r["bucket"] = ["Now" if i < 2 else "Next" if i < 4 else "Later" for i in range(len(r))]
    return r
