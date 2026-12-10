"""
Baseline: an extractive recap, the kind built into many call-recording tools.
It copies the most "important" lines of the transcript word for word and keeps
them in their original order. Importance = how many rare words the line has
(TF-IDF), with a bonus for lines containing numbers (amounts, dates, references).

Strength: it can never invent anything, because every word is copied.
Weakness: it cannot tell a final answer from one that was later changed, and it
leaves out anything that didn't make the cut.
"""
from __future__ import annotations

import math
import re
from collections import Counter

import pandas as pd

WORD_BUDGET = 70   # about the same length as the AI recaps
STOP = set("a an and are as at be but by can do for from have i i'm i've if in is it it's just me my no "
           "of on or so that the this to we we'll we're what when will with you you'd you'll your yes "
           "okay thanks thank please".split())


def _lines(transcript: str) -> list[str]:
    return [l for l in transcript.split("\n") if l.strip()]


def _words(line: str) -> list[str]:
    return [w for w in re.findall(r"[a-z0-9£]+", line.lower().split(":", 1)[-1]) if w not in STOP]


def build_idf(transcripts: list[str]) -> dict[str, float]:
    docs = [set(_words(l)) for t in transcripts for l in _lines(t)]
    df = Counter(w for d in docs for w in d)
    return {w: math.log(len(docs) / c) for w, c in df.items()}


def extractive_recap(transcript: str, idf: dict[str, float], budget: int = WORD_BUDGET) -> str:
    lines = _lines(transcript)
    scored = []
    for i, l in enumerate(lines):
        w = _words(l)
        s = sum(idf.get(x, 0) for x in set(w)) / math.sqrt(len(w) + 1)
        s += 1.5 * len(re.findall(r"\d", l)) ** 0.5
        scored.append((s, i))
    keep, words = [], 0
    for s, i in sorted(scored, reverse=True):
        n = len(lines[i].split())
        if words + n > budget and keep:
            continue
        keep.append(i)
        words += n
    return "\n".join(lines[i] for i in sorted(keep))


def run_baseline(calls: pd.DataFrame) -> pd.DataFrame:
    idf = build_idf(calls.transcript.tolist())
    return pd.DataFrame({"call_id": calls.call_id,
                         "base_recap": [extractive_recap(t, idf) for t in calls.transcript]})
