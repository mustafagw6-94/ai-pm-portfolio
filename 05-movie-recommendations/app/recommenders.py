"""
The two ways of filling ReelNest's "Recommended for you" row.

  popularity    The 10 most-watched films the viewer hasn't seen yet. The same list
                for everyone (minus what they've watched). What most services show
                to new viewers, and a strong baseline: hits are hits for a reason.
  personalised  Item-to-item collaborative filtering ("viewers who watched X also
                watched Y"). For each film the viewer has seen, find films that the
                same audience also watched; add up the evidence and rank. Each pick
                comes with a reason: the film in the viewer's history it is most like.
                Viewers with very little history get the popularity list, so nobody
                gets an empty or random row.

No API key or model download: plain Python and numpy, under 1 ms per viewer.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

K = 10                     # size of the recommendation row
MIN_HISTORY = 1            # with no history at all, fall back to popularity (see cold-start test)
DISCOVERY = 0.7            # 0.5 = plain cosine similarity; higher = less weight on blockbusters,
                           # more on smaller films that the same audience loves (see the discovery dial)


class Catalogue:
    def __init__(self, films: pd.DataFrame, train: pd.DataFrame):
        self.films = films.reset_index(drop=True)
        self.idx = {f: i for i, f in enumerate(self.films.film_id)}
        self.users = sorted(train.user_id.unique())
        self.uidx = {u: i for i, u in enumerate(self.users)}
        m = np.zeros((len(self.users), len(self.films)), dtype=np.float32)
        m[[self.uidx[u] for u in train.user_id], [self.idx[f] for f in train.film_id]] = 1
        self.matrix = m
        self.counts = m.sum(0)


class Popularity:
    name = "popularity"

    def __init__(self, cat: Catalogue):
        self.cat = cat
        self.order = np.argsort(-cat.counts, kind="stable")

    def recommend(self, seen: set[int], k: int = K) -> list[tuple[int, int | None]]:
        return [(i, None) for i in self.order if i not in seen][:k]


class ItemToItem:
    name = "personalised"

    def __init__(self, cat: Catalogue, discovery: float = DISCOVERY):
        self.cat = cat
        m = cat.matrix
        co = m.T @ m                                     # how many viewers watched both films
        np.fill_diagonal(co, 0)
        n = cat.counts + 1
        # similarity of watched film i to candidate j; the candidate's own popularity is damped
        self.sim = co / (n[:, None] ** 0.5 * n[None, :] ** discovery)
        self.fallback = Popularity(cat)

    def recommend(self, seen: set[int], k: int = K) -> list[tuple[int, int | None]]:
        if len(seen) < MIN_HISTORY:
            return self.fallback.recommend(seen, k)
        hist = np.fromiter(seen, int)
        contrib = self.sim[hist]                         # rows: watched films, cols: candidates
        score = contrib.sum(0)
        score[hist] = -np.inf
        top = np.argsort(-score, kind="stable")[:k]
        return [(int(i), int(hist[contrib[:, i].argmax()])) for i in top]
