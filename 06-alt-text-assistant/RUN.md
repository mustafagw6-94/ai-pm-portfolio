# How to run: Alt-Text Assistant

You need Python 3.10 or newer.

```bash
cd portfolio/06-alt-text-assistant
pip install -r requirements.txt

streamlit run app/app.py           # open the app (works without an API key)
```

Optional steps:

```bash
python scripts/generate_images.py  # redraw the 30 images and rebuild the answer key
python app/evaluate.py             # re-run the checker and answer key on both methods
python app/ai_alt_text.py          # re-write every alt text with Claude (needs credentials)
```

Credentials for the live Claude step: `ant auth login`, or set `ANTHROPIC_API_KEY`.
Describing all 30 images costs well under $1.

## Folder map

| Path | What it is |
|---|---|
| `data/images/` | The 30 images |
| `data/images.csv` | What the CMS knows about each image: file name, kind, page, product name, caption |
| `data/answer_key.csv` | What a good alt text must mention, and whether it should be empty (decorative) |
| `app/baseline.py` | CMS default: product name or tidied-up file name |
| `app/ai_alt_text.py` | Claude prompt and runner (sends each image with its page context) |
| `app/checker.py` | Accessibility checker: six rules based on WCAG guidance |
| `app/evaluate.py` | Scores both methods, runs the wrong-colour blind-spot test, writes `output/` |
| `app/app.py` | The Streamlit app |
| `output/ai_alt_text.csv` | Saved Claude alt text (see the limitation note in the README) |
| `output/results.csv` | Every image with both alt texts, checker issues and what is missing |
| `output/evaluation_summary.json` | Headline numbers and monthly estimate |
| `output/wrong_colour_test.csv` | Claude's product descriptions with a wrong colour planted, and whether each check caught it |
