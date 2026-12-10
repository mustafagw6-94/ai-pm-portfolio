"""
Score popularity vs personalised recommendations, offline, on what each viewer watched next.

    python app/evaluate.py

Method: for every viewer, the last 5 films they watched are hidden. Both methods
recommend 10 films using only the earlier history. A recommendation "hits" if the
viewer really did watch it next.

Metrics:
  hit rate      share of viewers with at least one of the 10 picks among the 5 hidden films
  recall@10     share of the hidden films that were recommended
  coverage      share of the 300-film catalogue that appears in anyone's row
  long tail     share of recommendations that are NOT among the 30 most-watched films
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from recommenders import DISCOVERY, K, Catalogue, ItemToItem, Popularity  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "output"
HOLDOUT = 5
TOP_N_HITS = 30   # "the hits": the 30 most-watched films (10% of the catalogue)


def split(views: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    views = views.sort_values(["user_id", "watched_at"])
    rank = views.groupby("user_id").cumcount(ascending=False)
    return views[rank >= HOLDOUT], views[rank < HOLDOUT]


def history_band(n: int) -> str:
    return "new (3-5 films)" if n <= 5 else "regular (6-20)" if n <= 20 else "heavy (21+)"


def main() -> dict:
    films = pd.read_csv(ROOT / "data" / "films.csv")
    users = pd.read_csv(ROOT / "data" / "users.csv")
    train, test = split(pd.read_csv(ROOT / "data" / "views.csv"))
    cat = Catalogue(films, train)
    methods = {"popularity": Popularity(cat), "personalised": ItemToItem(cat)}
    hits_set = set(np.argsort(-cat.counts)[:TOP_N_HITS])

    seen = train.groupby("user_id").film_id.apply(lambda s: {cat.idx[f] for f in s}).to_dict()
    future = test.groupby("user_id").film_id.apply(lambda s: {cat.idx[f] for f in s}).to_dict()

    rows, rec_rows, shown = [], [], {m: set() for m in methods}
    for u in cat.users:
        row = {"user_id": u, "history": len(seen[u])}
        for m, model in methods.items():
            recs = model.recommend(seen[u])
            ids = [i for i, _ in recs]
            shown[m].update(ids)
            h = len(set(ids) & future[u])
            row[f"{m}_hits"] = h
            row[f"{m}_long_tail"] = sum(i not in hits_set for i in ids) / K
            for rank, (i, because) in enumerate(recs, 1):
                rec_rows.append({"user_id": u, "method": m, "rank": rank, "film_id": cat.films.film_id[i],
                                 "because_you_watched": cat.films.film_id[because] if because is not None else "",
                                 "watched_next": i in future[u]})
        rows.append(row)
    res = pd.DataFrame(rows).merge(users[["user_id", "segment"]], on="user_id")
    res["history_band"] = res.history.map(history_band)

    def stats(d: pd.DataFrame, m: str) -> dict:
        return {"hit_rate": round((d[f"{m}_hits"] > 0).mean(), 3),
                "recall_at_10": round(d[f"{m}_hits"].sum() / (HOLDOUT * len(d)), 3),
                "long_tail_share": round(d[f"{m}_long_tail"].mean(), 3)}

    summary = {"films": len(films), "viewers": len(res), "views_for_learning": len(train),
               "hidden_views": len(test), "row_size": K}
    for m in methods:
        summary[m] = {**stats(res, m), "catalogue_coverage": round(len(shown[m]) / len(films), 3)}
    segs = []
    for col in ("segment", "history_band"):
        for g, d in res.groupby(col):
            segs.append({"group_type": col, "group": g, "viewers": len(d),
                         **{f"{m}_{k}": v for m in methods for k, v in stats(d, m).items()}})
    by_seg = pd.DataFrame(segs)
    summary["by_group"] = {r.group: {"viewers": r.viewers, "popularity_hit_rate": r.popularity_hit_rate,
                                     "personalised_hit_rate": r.personalised_hit_rate} for r in by_seg.itertuples()}
    p, q = summary["popularity"]["hit_rate"], summary["personalised"]["hit_rate"]
    summary["relative_lift_hit_rate"] = round(q / p - 1, 3)

    # Variety: how many different genres appear in a row of 10 (a "filter bubble" check)
    genres = cat.films.genres.str.split("|")
    rec_df = pd.DataFrame(rec_rows)
    rec_df["gset"] = rec_df.film_id.map(dict(zip(cat.films.film_id, genres)))
    for m in methods:
        g = rec_df[rec_df.method == m].groupby("user_id").gset.apply(lambda s: len(set().union(*s)))
        summary[m]["genres_per_row"] = round(g.mean(), 1)

    # Cold start: pretend we only know each viewer's first n films. Which method should a new viewer get?
    raw = ItemToItem(cat)
    cold = []
    for n in (1, 2, 3, 5, 10):
        h = {"popularity": 0, "personalised": 0}
        eligible = [u for u in cat.users if len(seen[u]) >= n]
        for u in eligible:
            first = {cat.idx[f] for f in train[train.user_id == u].film_id.iloc[:n]}
            pop = {i for i, _ in methods["popularity"].recommend(first)}
            hist = np.fromiter(first, int)
            sc = raw.sim[hist].sum(0)
            sc[hist] = -np.inf
            per = set(np.argsort(-sc, kind="stable")[:K])
            h["popularity"] += bool(pop & future[u])
            h["personalised"] += bool(per & future[u])
        cold.append({"films_known": n, "viewers": len(eligible),
                     "popularity_hit_rate": round(h["popularity"] / len(eligible), 3),
                     "personalised_hit_rate": round(h["personalised"] / len(eligible), 3)})
    summary["cold_start"] = cold

    # Discovery dial: accuracy vs how much of the long tail gets shown
    dial = []
    for d in (0.5, 0.6, 0.7, 0.8, 0.9, 1.0):
        model = ItemToItem(cat, discovery=d)
        hit, tail, shown_d = [], [], set()
        for u in cat.users:
            ids = [i for i, _ in model.recommend(seen[u])]
            shown_d.update(ids)
            hit.append(bool(set(ids) & future[u]))
            tail.append(sum(i not in hits_set for i in ids) / K)
        dial.append({"discovery": d, "hit_rate": round(np.mean(hit), 3), "long_tail_share": round(np.mean(tail), 3),
                     "catalogue_coverage": round(len(shown_d) / len(films), 3), "chosen": d == DISCOVERY})
    summary["discovery_dial"] = dial

    OUT.mkdir(exist_ok=True)
    pd.DataFrame(dial).to_csv(OUT / "discovery_dial.csv", index=False)
    pd.DataFrame(cold).to_csv(OUT / "cold_start.csv", index=False)
    res.to_csv(OUT / "results_by_viewer.csv", index=False)
    by_seg.to_csv(OUT / "by_group.csv", index=False)
    pd.DataFrame(rec_rows).to_csv(OUT / "recommendations.csv", index=False)
    (OUT / "evaluation_summary.json").write_text(json.dumps(summary, indent=2))
    return summary


if __name__ == "__main__":
    print(json.dumps(main(), indent=2))
