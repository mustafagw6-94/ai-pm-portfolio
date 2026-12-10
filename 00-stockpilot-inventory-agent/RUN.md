# StockPilot prototype

StockPilot warns travel retail brands 2 to 3 months before a product runs low at an airport store, explains why, and drafts the reorder for a person to approve.

**Everything in `data/` is invented sample data.** To use real data, see [HOW_TO_USE_REAL_DATA.md](HOW_TO_USE_REAL_DATA.md).

## Run the demo on your computer (about 10 minutes the first time)

1. **Install Python 3.11 or newer** from [python.org/downloads](https://www.python.org/downloads/). On Windows, tick "Add Python to PATH" during install.
2. **Download this `stockpilot` folder** to your computer, for example to `Documents/stockpilot`.
3. **Open a terminal in that folder.** On Mac, right-click the folder in Finder, then Services, then "New Terminal at Folder". On Windows, open the folder, type `cmd` in the address bar and press Enter.
4. **Install the libraries** (once):
   ```
   pip install -r requirements.txt
   ```
5. **Start the demo:**
   ```
   cd app
   streamlit run app.py
   ```
   Your browser opens at http://localhost:8501. Press Ctrl+C in the terminal to stop it.

## Turn on the AI assistant (optional)

The alerts, charts and draft orders work without AI. The "Ask StockPilot" tab needs a Claude API key:

1. Sign up at [console.anthropic.com](https://console.anthropic.com) (this is separate from your claude.ai account) and add a small amount of credit, for example $5.
2. Create an API key under **API keys** and paste it into the sidebar field in the demo. It is kept only while the page is open.

Each question costs a few cents. The assistant uses Claude Opus 5.5.

## What's in the folder

| Path | What it is |
| --- | --- |
| `app/app.py` | The demo page: alerts, product view, AI chat, draft orders |
| `app/engine.py` | Forecast and alert logic, with comments explaining each step |
| `app/agent.py` | The AI assistant: Claude with 4 tools (list alerts, product outlook, stores and products, draft order) |
| `data/` | Invented sample data (20 products, 5 European airports, 104 weeks) |
| `scripts/generate_data.py` | Makes the sample data |
| `scripts/forecast_and_alerts.py` | Runs the forecast without the page and saves CSVs to `output/` |
| `output/` | Saved results and a summary of forecast accuracy |

## Demo script for a pitch (3 minutes)

1. Show the banner: sample data, 5 airports, 20 products.
2. On the latest week, show 67 Critical alerts. "This brand is about to miss Christmas."
3. In the sidebar, set "Run as if today were" to **05 Oct 2026**. Now most alerts are High, meaning there was still time to order. "With StockPilot 9 weeks earlier, they'd have ordered in time."
4. In Product view, pick Palma and SPF50 Sun Lotion or Pralines to show the seasonal curve and projected stock.
5. In Ask StockPilot, click "Brief me on this week's priorities", then "Draft the High-priority reorders". Show the drafts tab and export.
