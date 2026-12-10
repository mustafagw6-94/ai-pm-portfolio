"""
Baseline: spam rules, the way many review sites start.

Each rule that fires adds 1 to a review's risk score:
  link            a web address (".com", ".net", ".biz"...)
  phone           a phone number
  code            a discount code (capital letters + digits, e.g. "EAT50")
  shouting        "!!!" or two or more words in CAPITALS
  repetition      the same word three or more times
  brand_new       account under 7 days old with only 1 review
  burst           posted in a burst (5+ reviews of one restaurant within an hour)
  names_rival     names another restaurant on the site

Policy: a link, phone number or code = remove automatically (adverts are never allowed).
Everything else is ranked by score for the moderators.
"""
from __future__ import annotations

import re
from collections import Counter

import pandas as pd

PLACES = ["Olive & Ash", "The Copper Pot", "Saffron Lane", "Bao Down", "Little Lisbon", "Ember Grill",
          "Nonna's Table", "The Salt Room", "Tandoor Street", "Harbour Fish Bar", "Green Fork", "Pho Real"]
AUTO_REMOVE_RULES = {"link", "phone", "code"}


def rules_fired(r) -> list[str]:
    t = r.text
    low = t.lower()
    out = []
    if re.search(r"\b[\w-]+\.(com|net|biz|co|xyz|org|io)\b", low):
        out.append("link")
    if re.search(r"\b0\d{3,4}\s?\d{3}\s?\d{3,4}\b", t):
        out.append("phone")
    if re.search(r"\b[A-Z]{2,}\d{2,}\b", t):
        out.append("code")
    if "!!!" in t or len(re.findall(r"\b[A-Z]{3,}\b", t)) >= 2:
        out.append("shouting")
    words = [w for w in re.findall(r"[a-z]+", low) if len(w) > 3]
    if words and Counter(words).most_common(1)[0][1] >= 3:
        out.append("repetition")
    if r.account_age_days < 7 and r.account_reviews <= 1:
        out.append("brand_new")
    if str(r.posted_in_burst) == "True":
        out.append("burst")
    if any(p.lower() in low for p in PLACES if p != r.restaurant):
        out.append("names_rival")
    return out


def run_baseline(reviews: pd.DataFrame) -> pd.DataFrame:
    fired = [rules_fired(r) for r in reviews.itertuples()]
    return pd.DataFrame({
        "review_id": reviews.review_id,
        "base_rules": ["; ".join(f) for f in fired],
        "base_score": [len(f) for f in fired],
        "base_auto_remove": [bool(AUTO_REMOVE_RULES & set(f)) for f in fired],
    })
