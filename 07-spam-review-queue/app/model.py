"""
AI spam model: learns from last month's reviews that moderators already checked.

Inputs for each review:
  - the text, turned into an embedding (256 numbers that capture meaning) by WordLlama
    (16 MB, runs on a laptop CPU, no API key, no internet)
  - account signals: account age, number of reviews, posted in a burst, star rating
A logistic regression turns these into a spam probability from 0 to 1.

The queue policy (see queue.py) then decides, from that probability, what is removed
automatically, what a moderator checks, and what is published.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression


def load_wordllama():
    try:
        import wordllama
        from wordllama import WordLlama
    except ImportError:
        return None
    return WordLlama.load(cache_dir=Path(wordllama.__file__).parent, disable_download=True)


def account_features(df: pd.DataFrame) -> np.ndarray:
    return np.column_stack([
        np.log1p(df.account_age_days) / 7, np.log1p(df.account_reviews) / 4,
        df.posted_in_burst.astype(str).eq("True").astype(float),
        df.stars.eq(5).astype(float), df.stars.eq(1).astype(float),
    ])


class SpamModel:
    def __init__(self, history: pd.DataFrame, model=None):
        self.model = model or load_wordllama()
        if self.model is None:
            raise RuntimeError("wordllama is not installed: pip install wordllama")
        self.clf = LogisticRegression(alpha=0.1, max_iter=3000).fit(self.features(history), history.is_spam.astype(bool))

    def features(self, df: pd.DataFrame) -> np.ndarray:
        e = np.asarray(self.model.embed(df.text.tolist()), dtype=float)
        e /= np.linalg.norm(e, axis=1, keepdims=True)
        return np.hstack([e, account_features(df)])

    def predict(self, df: pd.DataFrame) -> np.ndarray:
        return self.clf.predict_proba(self.features(df))[:, list(self.clf.classes_).index(True)]
