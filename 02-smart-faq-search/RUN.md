# How to run: Smart FAQ Search

You need Python 3.10 or newer. No API key and no internet connection are needed after installing.

```bash
cd portfolio/02-smart-faq-search
pip install -r requirements.txt

streamlit run app/app.py           # open the app
```

Optional steps:

```bash
python scripts/generate_data.py    # rebuild the help-centre articles, questions and answer key
python app/evaluate.py             # re-run all three searches on every question and re-score them
```

The semantic model (WordLlama, 16 MB) is included in the `wordllama` package, so nothing is downloaded at run time.
If `wordllama` is missing, the app still opens: the comparison tabs use the saved results in `output/`, and live search shows keyword results only.

## Folder map

| Path | What it is |
|---|---|
| `data/faq.csv` | The 52 ShopNest help-centre articles |
| `data/questions.csv` | The 206 test questions, as customers typed them |
| `data/gold_answers.csv` | Answer key: the correct article (or NONE) and the question type |
| `app/search.py` | Keyword search (BM25), semantic search (WordLlama) and the hybrid |
| `app/evaluate.py` | Scores all three methods, picks the confidence cut-offs, writes `output/` |
| `app/app.py` | The Streamlit app |
| `output/results.csv` | Every question with each method's top 3 articles, confidence and outcome |
| `output/evaluation_summary.json` | Headline numbers, cut-offs and the impact estimate |
| `output/by_question_type.csv` | Accuracy by question type (keyword, short, typo, paraphrase, no answer) |
| `output/misses.csv` | Every question where at least one method got it wrong |
