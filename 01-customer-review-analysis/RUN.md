# How to run: Customer Review Analysis

You need Python 3.10 or newer.

```bash
cd portfolio/01-customer-review-analysis
pip install -r requirements.txt

streamlit run app/app.py           # open the app (works without an API key)
```

Optional steps:

```bash
python scripts/generate_reviews.py # rebuild the synthetic reviews and answer key
python app/evaluate.py             # re-score baseline vs Claude, rebuild roadmaps
python app/ai_classifier.py        # re-label every review with Claude (needs credentials)
```

Credentials for the live Claude step: `ant auth login`, or set `ANTHROPIC_API_KEY`.
Labelling all 237 reviews costs well under $1.

## Folder map

| Path | What it is |
|---|---|
| `data/reviews.csv` | The 237 reviews, as an analyst would receive them |
| `data/gold_labels.csv` | Answer key: planted theme and sentiment per review |
| `app/taxonomy.py` | The 9 themes and what each one means |
| `app/baseline.py` | Keyword rules + star rating baseline |
| `app/ai_classifier.py` | Claude prompt, output format and batch runner |
| `app/roadmap.py` | Priority score and Now / Next / Later buckets |
| `app/evaluate.py` | Scores both methods and writes everything in `output/` |
| `output/ai_labels.csv` | Saved Claude labels (see the limitation note in the README) |
| `output/evaluation_summary.json` | Headline numbers |
| `output/per_theme.csv` | Recall and precision per theme |
| `output/roadmap_*.csv` | Roadmap from the answer key, the baseline and Claude |
| `output/disagreements.csv` | Every review where a method got it wrong |
