"""
The three search methods compared in this project.

  keyword   BM25, the standard ranking behind most help-centre and site search boxes
            (Elasticsearch, Zendesk, Algolia-style). Lower-cases, drops filler words,
            strips simple word endings ("cancelled" -> "cancel"), then scores articles
            by how many rare query words they contain.
  semantic  Turns the question and every article into a list of numbers (an "embedding")
            that captures meaning, then ranks articles by how close they are.
            Model: WordLlama l2_supercat (16 MB, runs on a laptop CPU, no API key, no internet).
  hybrid    Blends both scores, so exact matches (product names, "VAT", "Klarna") still win
            while meaning-based matches fill the gaps.

Every method returns a ranked list and a confidence score for the top result.
Below a threshold the product shows "No good match, contact support" instead of a guess.
"""
from __future__ import annotations

import math
import re
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]

STOPWORDS = set("""
a an and are as at be been but by can could do does did for from get got had has have how i i'm if in
into is it it's its just me my of on or our so that the their them then there they this to too up us
was we were what when where which who why will with would you your yours i've ive im dont don't can't
cant won't wont isn't isnt
""".split())


def stem(word: str) -> str:
    """Very light stemmer: enough to match 'cancelled' with 'cancel', 'items' with 'item'."""
    for suffix in ("ations", "ation", "ingly", "ing", "led", "ed", "ies", "es", "s"):
        if word.endswith(suffix) and len(word) - len(suffix) >= 3:
            word = word[: -len(suffix)]
            if suffix == "ies":
                word += "y"
            break
    return word


def tokenize(text: str) -> list[str]:
    words = re.findall(r"[a-z0-9£]+", text.lower().replace("'", ""))
    return [stem(w) for w in words if w not in STOPWORDS]


def doc_text(row) -> str:
    return f"{row.title}. {row.body}"


class KeywordSearch:
    """BM25 (k1=1.5, b=0.75). Titles are counted twice, as most help-centre search does."""

    def __init__(self, faq: pd.DataFrame, k1: float = 1.5, b: float = 0.75):
        self.ids = faq.faq_id.tolist()
        self.docs = [tokenize(f"{r.title} {r.title} {r.body}") for r in faq.itertuples()]
        self.k1, self.b = k1, b
        self.avgdl = sum(map(len, self.docs)) / len(self.docs)
        self.tf = [Counter(d) for d in self.docs]
        n = len(self.docs)
        df = Counter(t for d in self.docs for t in set(d))
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}

    def scores(self, query: str) -> np.ndarray:
        q = tokenize(query)
        out = np.zeros(len(self.docs))
        for i, (tf, d) in enumerate(zip(self.tf, self.docs)):
            norm = self.k1 * (1 - self.b + self.b * len(d) / self.avgdl)
            out[i] = sum(self.idf.get(t, 0) * tf[t] * (self.k1 + 1) / (tf[t] + norm) for t in q if t in tf)
        return out


def load_wordllama():
    """Load the bundled WordLlama model fully offline. Returns None if the package is missing."""
    try:
        import wordllama
        from wordllama import WordLlama
    except ImportError:
        return None
    # The weights and tokenizer ship inside the pip package; point the loader there so it never downloads.
    return WordLlama.load(cache_dir=Path(wordllama.__file__).parent, disable_download=True)


class SemanticSearch:
    """Cosine similarity (0 = unrelated, 1 = same meaning) between WordLlama embeddings."""

    def __init__(self, faq: pd.DataFrame, model=None):
        self.model = model or load_wordllama()
        if self.model is None:
            raise RuntimeError("wordllama is not installed: pip install wordllama")
        self.ids = faq.faq_id.tolist()
        # Each article is compared twice: by its title (short, question-like) and by title + body
        # (more detail). The two similarities are averaged.
        self.title_emb = self._embed(faq.title.tolist())
        self.full_emb = self._embed([doc_text(r) for r in faq.itertuples()])

    def _embed(self, texts: list[str]) -> np.ndarray:
        e = np.asarray(self.model.embed(texts), dtype=float)
        return e / np.linalg.norm(e, axis=1, keepdims=True)

    def scores(self, query: str) -> np.ndarray:
        q = self._embed([query])[0]
        return (self.title_emb @ q + self.full_emb @ q) / 2


def hybrid_scores(kw: np.ndarray, sem: np.ndarray, weight_semantic: float = 0.7, kw_cap: float = 12.0) -> np.ndarray:
    """Blend: semantic similarity (0..1) plus keyword score squashed to 0..1 (capped at kw_cap)."""
    return weight_semantic * sem + (1 - weight_semantic) * np.minimum(kw, kw_cap) / kw_cap


# Confidence thresholds: below these, show "No good match, contact support".
# Chosen in evaluate.py (see README, Results) and saved to output/thresholds.json.
DEFAULT_THRESHOLDS = {"keyword": 0.01, "semantic": 0.30, "hybrid": 0.30}
