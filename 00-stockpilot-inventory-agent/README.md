# 00 · StockPilot: AI Inventory Agent

**Warn a travel retail brand 2 to 3 months before a product runs out at an airport store, explain why, and draft the reorder for a person to approve.**

> The brand, its 20 products and 5 airport stores (London Heathrow T5, Paris CDG 2E, Frankfurt T1, Palma, Dublin T2) are fictional. The 104 weeks of sales, stock, orders and passenger numbers are synthetic, with a known problem built in, so every result can be checked. How to run it: [RUN.md](RUN.md). Using real data: [HOW_TO_USE_REAL_DATA.md](HOW_TO_USE_REAL_DATA.md).

---

## 1. Problem

A brand that sells perfume, beauty, liquor and chocolate in airport shops has to send stock 6 to 8 weeks before it reaches the shelf. Demand swings hard with the seasons: gifts at Christmas, sun lotion in summer, half-term holidays, and a leisure airport like Palma that is busy in August and quiet in January.

Today the reorder rule looks at **the last 4 weeks of sales**. That works in a flat month and fails right before every peak: by the time sales rise, it is too late to order.

- **Cost:** **12.9% of demand is lost** to empty shelves (26% at Palma), about **€2.2M of lost sales on €16.5M of revenue**.
- **Hidden failure:** the stock report looks fine until the week the shelf is empty.

**Persona:** a travel retail account manager responsible for keeping five airport stores in stock. They have a spreadsheet, retailer sell-out reports, and no time.

**Question this project answers:** can a forecast that uses seasonality and passenger numbers, plus an AI assistant on top, warn early enough to order in time, and is it clearly better than the "last 4 weeks" rule?

## 2. Prototype

A small Python app in three layers:

1. **Forecast:** units sold per 1,000 passengers for each product and store, taken from the same week last year (to capture the season), multiplied by the passenger outlook for the next 13 weeks. Weeks with an empty shelf are left out so they don't drag the forecast down.
2. **Alerts:** project stock week by week (current stock, plus open orders as they land, minus forecast demand). Raise an alert when stock falls below 2 weeks of demand:
   - **Critical:** the gap arrives before a normal order could land. Expedite or transfer stock.
   - **High:** a normal order fixes it, but it must be placed within 2 weeks.
   - **Watch:** order later; the alert gives the order-by week.
3. **AI agent:** Claude (Opus 5.5) with 4 tools (list alerts, product outlook, stores and products, draft purchase order). The account manager asks *"Brief me on this week's priorities"* or *"Draft the High-priority reorders"* in plain English. The agent reads the numbers through the tools, explains the cause in business terms, and prepares draft orders.

Design rules that matter for product quality:
- **The agent never invents numbers.** It must look them up with a tool before answering.
- **The agent never sends an order.** Drafts wait for a person to approve them.
- **The forecast works without AI.** Alerts, charts and drafts run with no API key; the AI is the interface, not the maths.

Files: [`app/engine.py`](app/engine.py) (forecast and alerts), [`app/agent.py`](app/agent.py) (the AI agent), [`app/app.py`](app/app.py) (the Streamlit app).

## 3. Baseline

The bar to beat is **the brand's current rule: reorder based on the average of the last 4 weeks of sales.** It is what many brands actually do in a spreadsheet. It is simple, free and easy to explain, so it is a fair baseline.

Both are scored on the **last 13 weeks of real (synthetic) sales**, which the forecast did not see, using **WAPE** (weighted average percentage error: total forecast miss as a share of total sales; lower is better). Only weeks with stock on the shelf count, since an empty shelf hides true demand.

A second check: **run StockPilot as if it were 5 October 2026** (9 weeks earlier) and see whether it would have warned about the stock-outs that then actually happened before 30 November.

## 4. Results

| | "Last 4 weeks" rule | StockPilot |
|---|---|---|
| Forecast error (WAPE, last 13 weeks) | 66.1% | **16.2%** |
| Forecast accuracy (100% minus WAPE) | 34% | **84%** |
| Stock-outs from 5 Oct to 30 Nov that were flagged on 5 Oct | no alerts (the rule has none) | **26 of 26** |
| Reorders flagged in time for Christmas (run on 5 Oct) | n/a | **about €350k** |
| Alerts if run today (7 Dec) | n/a | 125 (67 Critical, 36 High, 22 Watch) |
| Running cost | Free | Forecast free; AI assistant a few cents per question |

**What the numbers mean for a PM**

- **The value is time, not accuracy alone.** On 7 December most alerts are Critical: it is too late to fix Christmas with normal orders. Run 9 weeks earlier, most are High: there is still time to order. The product is the 9-week head start.
- **Seasonality is the whole story.** The old rule's error is 4× higher because it looks backwards. Using last year's season plus passenger numbers fixes most of it without any AI.
- **The AI is the interface, not the forecast.** The forecast is plain statistics. Claude's job is to turn 125 rows of alerts into *"three things to do this week and why"*, and to draft the orders. That is what makes a busy account manager actually use it.
- **26 of 26 is recall, not precision.** Every real stock-out was flagged, but some December alerts can't be checked yet, so some may be false alarms.

**Trade-offs**

| | "Last 4 weeks" rule | StockPilot |
|---|---|---|
| Accuracy before peaks | Misses every peak | Catches seasonal peaks |
| Explainability | Very easy | Easy for the forecast; the AI explains in words |
| Data needed | Sales only | Sales, stock, open orders and passenger numbers, 52+ weeks |
| Risk | Quiet stock-outs | False alarms that cost money if ordered blindly; AI could misstate a number |
| Upkeep | None | Data feeds each week; prompt and tools re-tested on changes |

**⚠️ Honest limitations.**
- The data is synthetic and was generated with a known reorder problem, so the gap to the baseline is cleaner than real life.
- Easter moves each year, but the forecast matches by calendar week, so Easter products peak about a week late.
- Safety stock is a flat 2 weeks for every product. A real version would set it per product.
- The AI assistant was tested by hand on demo questions, not with a scored test set.

## 5. Product decision

**Decision: pilot StockPilot with one brand on real data for one season. The forecast and alerts drive the weekly order review; the AI agent briefs and drafts, and a person approves every order.**

**Why:** the forecast cuts error from 66% to 16% and gives a 9-week head start before peaks, which is when lost sales happen. The AI layer is cheap and turns a table of alerts into actions. The main risks are bad input data and over-trusting drafts, so the pilot is designed around those.

**Pilot plan and guardrails**

1. **Before the pilot:** load 2 years of one brand's real sell-out data. Back-test on the last peak season. Go ahead only if WAPE is **under 30%** and StockPilot would have flagged **at least 80%** of real stock-outs at least 6 weeks ahead.
2. **Human approval, always:** the agent drafts orders, never sends them. Drafts show the alert, forecast and reasoning.
3. **Grounded answers:** the agent may only quote numbers it got from a tool. Spot-check 20 answers a month against the data.
4. **Track false alarms:** log every alert the account manager rejects and why. If more than 30% are rejected, tune safety stock per product.
5. **Data privacy:** retailer sell-out data is confidential. Check trading terms before sending it to any AI API, and keep the AI optional.

**Success metrics:** lost sales from empty shelves down from 12.9% to **under 6%** over the pilot season; weekly order review time down by half; at least 70% of draft orders approved with little or no change.

**What would change the decision:** real-data WAPE above 30%, account managers ignoring the alerts, or retailers refusing to share weekly data.
