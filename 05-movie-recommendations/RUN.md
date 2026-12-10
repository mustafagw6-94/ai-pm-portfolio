# How to run: Movie Recommendation System

You need Python 3.10 or newer. No API key and no internet connection are needed after installing.

```bash
cd portfolio/05-movie-recommendations
pip install -r requirements.txt

streamlit run app/app.py           # open the app
```

Optional steps:

```bash
python scripts/generate_data.py    # rebuild the films, viewers and viewing history
python app/evaluate.py             # re-run both recommenders for every viewer and re-score them
```

## Folder map

| Path | What it is |
|---|---|
| `data/films.csv` | The 300 made-up films: title, genres, year, running time |
| `data/views.csv` | Every view: viewer, film, time. Each viewer's last 5 are the hidden test |
| `data/users.csv` | Viewers with their kind (mainstream, focused, niche) and hidden favourite genres, used only for analysis |
| `app/recommenders.py` | Popularity list and item-to-item personalised recommender |
| `app/evaluate.py` | Scores both, by kind of viewer, plus the discovery dial and the new-viewer test; writes `output/` |
| `app/app.py` | The Streamlit app |
| `output/evaluation_summary.json` | Headline numbers |
| `output/recommendations.csv` | Every viewer's 10 picks from each method, the "because you watched" film, and whether it was watched next |
| `output/results_by_viewer.csv` | Hits per viewer for each method |
| `output/by_group.csv` | Results by kind of viewer and by length of history |
| `output/discovery_dial.csv` | Accuracy vs catalogue use at each discovery setting |
| `output/cold_start.csv` | Hit rate when only the first 1, 2, 3, 5 or 10 films are known |
