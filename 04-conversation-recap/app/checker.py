"""
Automatic fact checker: the guardrail that makes AI recaps safe to use.

It pulls every checkable detail out of a recap (money amounts, policy and claim
numbers, postcodes, dates, weekdays, day-of-month like "12th", card endings, "N weeks"
and "N working days") and looks for each one in the transcript. A detail that is
not in the transcript is "unsupported": either made up or wrongly copied.

What it cannot see: a made-up statement with no number or date in it, e.g.
"customer asked for a manager". That gap is measured in evaluate.py.
"""
from __future__ import annotations

import re

MONTHS = "January|February|March|April|May|June|July|August|September|October|November|December"
WEEKDAYS = "Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday"
PATTERNS = [
    r"£\s?\d[\d,]*(?:\.\d\d)?",                    # money
    r"\b(?:HH|CLM)-\d+\b",                          # policy / claim numbers
    r"\b[A-Z]{1,2}\d{1,2}\s?\d[A-Z]{2}\b",          # postcodes
    rf"\b\d{{1,2}}(?:st|nd|rd|th)?\s+(?:{MONTHS})\b",  # dates
    rf"\b(?:{WEEKDAYS})\b",                          # weekdays
    r"\b\d{1,2}(?:st|nd|rd|th)\b",                   # day of month
    r"\bending \d{4}\b",                             # card endings
    r"\b\d+ (?:weeks?|working days|hours|days)\b",   # durations
]


def _norm(s: str) -> str:
    s = s.lower().replace(",", "")
    s = re.sub(r"(\d)(st|nd|rd|th)\b", r"\1", s)
    return re.sub(r"\s+", " ", s).strip()


def details(text: str) -> list[str]:
    found = []
    for p in PATTERNS:
        found += [m.group(0) for m in re.finditer(p, text)]
    return list(dict.fromkeys(found))


def unsupported(recap: str, transcript: str) -> list[str]:
    t = _norm(transcript)
    return [d for d in details(recap) if _norm(d) not in t]
