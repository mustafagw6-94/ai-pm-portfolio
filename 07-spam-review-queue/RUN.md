# How to run: Spam Review Queue

You need Python 3.10 or newer. No API key and no internet connection are needed after installing.

```bash
cd portfolio/07-spam-review-queue
pip install -r requirements.txt

streamlit run app/app.py           # open the app
```

Optional steps:

```bash
python scripts/generate_data.py    # rebuild the past reviews, today's reviews and the answer key
python app/evaluate.py             # retrain the AI model, re-run the queue at every capacity and re-score
```

The AI model (WordLlama, 16 MB) is included in the `wordllama` package, so nothing is downloaded at run time.
If `wordllama` is missing, the app still opens: the comparison tabs use the saved results in `output/`, and "Try a review" shows the rules only.

## Folder map

| Path | What it is |
|---|---|
| `data/history_reviews.csv` | 4,000 past reviews with the moderators' decision (what the AI learns from) |
| `data/today_reviews.csv` | One day of 3,000 new reviews, with account signals |
| `data/gold_labels.csv` | Answer key: spam or genuine, kind of spam, hard genuine cases, seen or new wording |
| `app/baseline.py` | The eight spam rules |
| `app/model.py` | The AI model (WordLlama + account signals + a small classifier) |
| `app/queue_policy.py` | Remove / moderate / publish, within the moderators' capacity |
| `app/evaluate.py` | Scores rules, AI and AI + advert rules at every capacity; writes `output/` |
| `app/app.py` | The Streamlit app |
| `output/results.csv` | Every review with the rules fired, the AI's spam probability and each method's action |
| `output/evaluation_summary.json` | Headline numbers at today's capacity |
| `output/capacity_tradeoff.csv` | Spam published and genuine reviews removed at each moderator capacity |
| `output/auto_remove_dial.csv` | Spam and genuine reviews the AI would remove at each confidence level |
| `output/mistakes.csv` | Spam that was published and genuine reviews that were removed by any method |
