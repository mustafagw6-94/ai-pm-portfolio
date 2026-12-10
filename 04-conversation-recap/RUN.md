# How to run: Conversation Recap Assistant

You need Python 3.10 or newer.

```bash
cd portfolio/04-conversation-recap
pip install -r requirements.txt

streamlit run app/app.py           # open the app (works without an API key)
```

Optional steps:

```bash
python scripts/generate_data.py    # rebuild the call transcripts and answer key
python app/evaluate.py             # re-score both recaps and re-run the fact checker test
python app/ai_recap.py             # re-write every recap with Claude (needs credentials)
```

Credentials for the live Claude step: `ant auth login`, or set `ANTHROPIC_API_KEY`.
Recapping all 30 calls costs well under $1.

## Folder map

| Path | What it is |
|---|---|
| `data/calls.csv` | The 30 call transcripts, with call type and whether a detail was corrected mid-call |
| `data/key_facts.csv` | Answer key: the facts each recap must contain, with a pattern that finds each one |
| `data/outdated.csv` | Values that were said and then changed (a recap should not give these as final) |
| `app/baseline.py` | Extractive baseline: copies the most important lines |
| `app/ai_recap.py` | Claude prompt and runner |
| `app/checker.py` | Fact checker: finds numbers, dates and references in a recap that are not in the call |
| `app/evaluate.py` | Scores both methods, tests the checker with planted errors, writes `output/` |
| `app/app.py` | The Streamlit app |
| `output/ai_recaps.csv` | Saved Claude recaps (see the limitation note in the README) |
| `output/results.csv` | Every call with both recaps, missing facts, outdated values and unsupported details |
| `output/evaluation_summary.json` | Headline numbers, checker test and monthly estimate |
| `output/by_fact.csv` | How often each kind of key fact made it into each method's recaps |
| `output/checker_test.csv` | Every planted error and whether the checker caught it |
