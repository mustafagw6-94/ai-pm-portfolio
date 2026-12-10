# How to run: Support Ticket Routing

You need Python 3.10 or newer. No API key and no internet connection are needed after installing.

```bash
cd portfolio/03-support-ticket-routing
pip install -r requirements.txt

streamlit run app/app.py           # open the app
```

Optional steps:

```bash
python scripts/generate_data.py    # rebuild the past tickets, new tickets and answer key
python app/evaluate.py             # retrain the AI router, re-run both methods and re-score them
```

The AI model (WordLlama, 16 MB) is included in the `wordllama` package, so nothing is downloaded at run time.
If `wordllama` is missing, the app still opens: the comparison tabs use the saved results in `output/`, and "Try a ticket" shows the keyword rules only.

## Folder map

| Path | What it is |
|---|---|
| `data/history_tickets.csv` | 900 past tickets with the team that handled them and whether they were escalated (what the AI learns from) |
| `data/new_tickets.csv` | 320 new tickets, as they arrive |
| `data/gold_labels.csv` | Answer key: correct team, needs a human now, kind of ticket, seen or new wording |
| `app/baseline.py` | Keyword rules for teams and alarm words for escalation |
| `app/router.py` | The AI router (WordLlama + two small classifiers) and the routing policy |
| `app/evaluate.py` | Scores both methods and writes everything in `output/` |
| `app/app.py` | The Streamlit app |
| `output/results.csv` | Every new ticket with both methods' decisions, the AI's confidence and escalation score |
| `output/evaluation_summary.json` | Headline numbers, cut-offs and the monthly estimate |
| `output/by_case_type.csv` | Right-team rate by kind of ticket (plain, indirect, multi-issue, trap, escalation) |
| `output/cutoff_tradeoff.csv` | Automated vs hand-sorted vs wrong team at every confidence cut-off |
| `output/misses.csv` | Every ticket where at least one method got the team or the escalation wrong |
