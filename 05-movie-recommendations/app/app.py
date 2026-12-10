"""
Movie Recommendation System: Streamlit app.

    streamlit run app/app.py

Needs no API key and no internet: the recommender is plain Python and numpy.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent))
import evaluate  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
st.set_page_config(page_title="Movie Recommendation System", layout="wide")


@st.cache_data
def load_all():
    summary = evaluate.main()
    o = ROOT / "output"
    return (summary, pd.read_csv(ROOT / "data" / "films.csv").set_index("film_id"), pd.read_csv(ROOT / "data" / "users.csv"),
            pd.read_csv(ROOT / "data" / "views.csv"), pd.read_csv(o / "recommendations.csv", keep_default_na=False),
            pd.read_csv(o / "by_group.csv"), pd.read_csv(o / "cold_start.csv"), pd.read_csv(o / "discovery_dial.csv"))


summary, films, users, views, recs, by_group, cold, dial = load_all()
p, a = summary["popularity"], summary["personalised"]

st.sidebar.title("Movie Recommendation System")
st.sidebar.caption(f"ReelNest is a fictional streaming service. {summary['films']} made-up films, "
                   f"{summary['viewers']:,} synthetic viewers, {summary['views_for_learning'] + summary['hidden_views']:,} views. "
                   "Each viewer's last 5 films are hidden and used to score the recommendations.")

tab_v, tab_cmp, tab_dial, tab_cold = st.tabs(["Pick a viewer", "Popularity vs personalised", "Discovery dial", "New viewers"])

with tab_v:
    st.header("What would this viewer see?")
    seg = st.radio("Kind of viewer", ["mainstream", "focused", "niche"], horizontal=True)
    uid = st.selectbox("Viewer", users[users.segment == seg].user_id.head(60))
    u = users.set_index("user_id").loc[uid]
    st.caption(f"Hidden taste (not used by the recommender): {u.favourite_genres.replace('|', ', ')} · {u.films_watched} films watched")
    hist = views[views.user_id == uid].film_id.tolist()
    st.markdown("**Recently watched (what the recommender knows):** " +
                " · ".join(f"{films.title[f]} *({films.genres[f].replace('|', ', ')})*" for f in hist[-11:-5]))
    st.markdown("**Watched next (hidden):** " + " · ".join(films.title[f] for f in hist[-5:]))
    c1, c2 = st.columns(2)
    for col, m, label in ((c1, "popularity", "Popular on ReelNest"), (c2, "personalised", "Recommended for you")):
        with col:
            st.subheader(label)
            r = recs[(recs.user_id == uid) & (recs.method == m)]
            st.dataframe(pd.DataFrame({
                "Film": r.film_id.map(films.title), "Genres": r.film_id.map(films.genres).str.replace("|", ", "),
                "Because you watched": r.because_you_watched.map(lambda f: films.title[f] if f else ""),
                "Watched next?": r.watched_next.map({True: "✅", False: ""}),
            }), hide_index=True, width="stretch")

with tab_cmp:
    st.header("Does personalisation beat the popularity list?")
    c = st.columns(4)
    c[0].metric("Viewers with a hit in their row", f"{a['hit_rate']:.0%}", f"{a['hit_rate'] - p['hit_rate']:+.0%} vs popularity")
    c[1].metric("Next films predicted (recall@10)", f"{a['recall_at_10']:.0%}", f"{a['recall_at_10'] - p['recall_at_10']:+.0%} vs popularity")
    c[2].metric("Catalogue ever recommended", f"{a['catalogue_coverage']:.0%}", f"popularity {p['catalogue_coverage']:.0%}", delta_color="off")
    c[3].metric("Picks outside the top 30 hits", f"{a['long_tail_share']:.0%}", f"popularity {p['long_tail_share']:.0%}", delta_color="off")
    st.subheader("Hit rate by kind of viewer")
    g = by_group[by_group.group_type == "segment"].set_index("group")
    st.bar_chart(g[["popularity_hit_rate", "personalised_hit_rate"]].rename(
        columns={"popularity_hit_rate": "Popularity", "personalised_hit_rate": "Personalised"}), stack=False)
    st.dataframe(by_group, hide_index=True)

with tab_dial:
    st.header("Accuracy vs discovery")
    st.caption("The discovery setting decides how much the recommender favours smaller films the viewer's 'taste neighbours' "
               "love over blockbusters. Too low: everyone gets the same hits. Too high: obscure picks nobody watches.")
    st.line_chart(dial.set_index("discovery")[["hit_rate", "long_tail_share", "catalogue_coverage"]])
    st.dataframe(dial, hide_index=True)

with tab_cold:
    st.header("How soon can we personalise a new viewer?")
    st.caption("Pretend we only know each viewer's first few films. Which row should they get?")
    st.line_chart(cold.set_index("films_known")[["popularity_hit_rate", "personalised_hit_rate"]].rename(
        columns={"popularity_hit_rate": "Popularity", "personalised_hit_rate": "Personalised"}))
    st.dataframe(cold, hide_index=True)
