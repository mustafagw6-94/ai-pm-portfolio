"""
Generate a film catalogue and viewing history for ReelNest, a FICTIONAL streaming service.

Why synthetic: every viewer has a hidden "taste" (how much they like each genre), so
we know what a good recommendation looks like and can score methods fairly.
All film titles are made up.

How viewing is simulated: a viewer picks a film with a probability that grows with
  (how popular the film is) x (how well its genres match the viewer's taste).
Three kinds of viewer:
  mainstream  - mostly watch popular films across many genres         (55%)
  focused     - strong taste for 1-2 genres, popular or not            (35%)
  niche       - love 1 small genre (e.g. documentaries, anime) deeply  (10%)
Each viewer's last 5 films are held back as the "future" that recommendations must predict.

Run:  python scripts/generate_data.py
Out:  data/films.csv     300 films: id, title, genres, year, runtime
      data/views.csv     viewing history: user_id, film_id, watched_at (the last 5 per user are the test)
      data/users.csv     user_id, segment, signup_date, favourite genres (hidden taste; used only for analysis)
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

SEED = 5
ROOT = Path(__file__).resolve().parents[1]
N_FILMS, N_USERS = 300, 2000

GENRES = ["Drama", "Comedy", "Action", "Thriller", "Romance", "Sci-Fi", "Horror", "Animation",
          "Documentary", "Crime", "Fantasy", "Anime"]
# How common each genre is in the catalogue and in mainstream taste
GENRE_WEIGHT = np.array([14, 13, 12, 11, 8, 7, 6, 6, 5, 8, 6, 4], dtype=float)

ADJ = ["Silent", "Broken", "Golden", "Hidden", "Midnight", "Paper", "Crimson", "Quiet", "Electric", "Hollow",
       "Northern", "Glass", "Wild", "Iron", "Velvet", "Lonely", "Burning", "Distant", "Little", "Endless",
       "Copper", "Frozen", "Secret", "Lucky", "Restless"]
NOUN = ["Harbour", "Orchard", "Signal", "Kingdom", "Lantern", "Tide", "Circuit", "Meadow", "Engine", "Promise",
        "Comet", "Alley", "Garden", "Frontier", "Echo", "Summer", "Island", "Detour", "Machine", "Letter",
        "Canyon", "Parade", "Shelter", "Voyage", "Rivals"]


def main() -> None:
    rng = np.random.default_rng(SEED)
    # ---------------------------------------------------------------- films
    titles = set()
    while len(titles) < N_FILMS:
        a, n = rng.choice(ADJ), rng.choice(NOUN)
        form = rng.integers(0, 4)
        titles.add([f"The {a} {n}", f"{a} {n}", f"{n} of the {a}", f"{'An' if a[0] in 'AEIOU' else 'A'} {a} {n}"][form])
    titles = sorted(titles)
    rng.shuffle(titles)
    film_genres = np.zeros((N_FILMS, len(GENRES)))
    gnames = []
    for i in range(N_FILMS):
        g1 = rng.choice(len(GENRES), p=GENRE_WEIGHT / GENRE_WEIGHT.sum())
        gs = [g1]
        if rng.random() < 0.45:
            g2 = rng.choice(len(GENRES), p=GENRE_WEIGHT / GENRE_WEIGHT.sum())
            if g2 != g1:
                gs.append(g2)
        film_genres[i, gs] = 1
        gnames.append("|".join(GENRES[g] for g in gs))
    # Popularity: a long tail. A few big hits, many small films.
    popularity = rng.pareto(1.3, N_FILMS) + 0.2
    popularity /= popularity.max()
    films = pd.DataFrame({
        "film_id": [f"M{i:03d}" for i in range(N_FILMS)], "title": titles, "genres": gnames,
        "year": rng.integers(1995, 2027, N_FILMS), "runtime_min": rng.integers(82, 165, N_FILMS),
    })

    # ---------------------------------------------------------------- users
    segs = rng.choice(["mainstream", "focused", "niche"], N_USERS, p=[0.55, 0.35, 0.10])
    taste = np.zeros((N_USERS, len(GENRES)))
    fav = []
    niche_genres = [GENRES.index(g) for g in ["Documentary", "Anime", "Horror", "Animation"]]
    for u, s in enumerate(segs):
        if s == "mainstream":
            t = rng.dirichlet(GENRE_WEIGHT / 2)
            pop_power = 1.0
        elif s == "focused":
            t = rng.dirichlet(np.ones(len(GENRES)) * 0.3) * 0.3
            for g in rng.choice(len(GENRES), 2, replace=False):
                t[g] += 0.35
            pop_power = 0.5
        else:
            t = np.full(len(GENRES), 0.01)
            t[rng.choice(niche_genres)] = 1.0
            pop_power = 0.25
        taste[u] = t / t.sum()
        fav.append("|".join(GENRES[g] for g in np.argsort(-taste[u])[:2]))
        taste[u] = taste[u]
        segs[u] = s
    pop_power = np.where(segs == "mainstream", 1.0, np.where(segs == "focused", 0.5, 0.25))
    n_views = np.clip(rng.negative_binomial(3, 0.12, N_USERS) + 8, 8, 80)   # at least 8: 3+ to learn from, 5 to test

    rows = []
    start = pd.Timestamp("2026-01-01")
    for u in range(N_USERS):
        match = film_genres @ taste[u] / np.maximum(film_genres.sum(1), 1)
        w = (popularity ** pop_power[u]) * (match ** 2 + 1e-4)
        p = w / w.sum()
        k = min(n_views[u], N_FILMS)
        picks = rng.choice(N_FILMS, k, replace=False, p=p)
        days = np.sort(rng.integers(0, 330, k))
        for f, d in zip(picks, days):
            rows.append((f"U{u:04d}", f"M{f:03d}", start + pd.Timedelta(days=int(d), hours=int(rng.integers(8, 24)))))
    views = pd.DataFrame(rows, columns=["user_id", "film_id", "watched_at"]).sort_values(["user_id", "watched_at"])
    users = pd.DataFrame({"user_id": [f"U{u:04d}" for u in range(N_USERS)], "segment": segs,
                          "favourite_genres": fav, "films_watched": n_views})

    data = ROOT / "data"
    films.to_csv(data / "films.csv", index=False)
    views.to_csv(data / "views.csv", index=False)
    users.to_csv(data / "users.csv", index=False)
    print(f"{len(films)} films, {len(users)} users, {len(views)} views")
    print(users.segment.value_counts().to_string())


if __name__ == "__main__":
    main()
