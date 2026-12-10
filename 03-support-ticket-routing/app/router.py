"""
AI router: learns from last quarter's tickets, which the support team already sorted.

  1. Every ticket is turned into an embedding: a list of 256 numbers that captures
     what it means. Model: WordLlama (16 MB, runs on a laptop CPU, no API key, no internet).
  2. Two small classifiers (logistic regression) are trained on the 900 past tickets:
       - queue model:      which of the 5 teams should handle it, with a confidence (0..1)
       - escalation model: how likely it is that a senior person must step in now
  3. The routing policy turns those numbers into an action:
       - escalation score above ESCALATE_AT          -> "needs a human now" (priority queue)
       - queue confidence below CONFIDENT_AT         -> "triage" (a person sorts it)
       - otherwise                                   -> straight to the predicted team

The two cut-offs are product decisions, not model settings. evaluate.py shows the
trade-off at every value so the PM can pick one.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression

ROOT = Path(__file__).resolve().parents[1]

CONFIDENT_AT = 0.50   # below this queue confidence, send to triage
ESCALATE_AT = 0.30    # above this escalation score, send to a senior person


def load_wordllama():
    """Load the bundled WordLlama model fully offline. Returns None if the package is missing."""
    try:
        import wordllama
        from wordllama import WordLlama
    except ImportError:
        return None
    return WordLlama.load(cache_dir=Path(wordllama.__file__).parent, disable_download=True)


class AIRouter:
    def __init__(self, history: pd.DataFrame, model=None):
        self.model = model or load_wordllama()
        if self.model is None:
            raise RuntimeError("wordllama is not installed: pip install wordllama")
        x = self.embed(history.text.tolist())
        self.queue_clf = LogisticRegression(alpha=0.1, max_iter=2000).fit(x, history.routed_queue)
        self.esc_clf = LogisticRegression(alpha=0.1, max_iter=2000, class_weight="balanced").fit(
            x, history.escalated.astype(bool))

    def embed(self, texts: list[str]) -> np.ndarray:
        e = np.asarray(self.model.embed(texts), dtype=float)
        return e / np.linalg.norm(e, axis=1, keepdims=True)

    def predict(self, texts: list[str]) -> pd.DataFrame:
        x = self.embed(texts)
        p = self.queue_clf.predict_proba(x)
        esc = self.esc_clf.predict_proba(x)[:, list(self.esc_clf.classes_).index(True)]
        return pd.DataFrame({
            "ai_top_queue": self.queue_clf.classes_[p.argmax(1)],
            "ai_confidence": p.max(1).round(3),
            "ai_escalation_score": esc.round(3),
        })


def apply_policy(top_queue, confidence, esc_score, confident_at=CONFIDENT_AT, escalate_at=ESCALATE_AT):
    """Returns (queue the ticket is sent to, needs a human now?)."""
    needs_human = esc_score >= escalate_at
    queue = top_queue if confidence >= confident_at else "triage"
    return queue, needs_human
