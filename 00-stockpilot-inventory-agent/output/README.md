# StockPilot step 2 results: forecast and alerts

Produced by `../scripts/forecast_and_alerts.py` (logic in `../app/engine.py`) from the fake demo data in `../data/`.

## How it works
1. **Conversion rate:** units sold per 1,000 passengers, per product and store, using only weeks the shelf was not empty.
2. **Seasonality:** the conversion rate in the same week last year (plus or minus one week) captures gifting at Christmas, sun lotion in summer and so on.
3. **Forecast:** passenger outlook × seasonal conversion rate, for 13 weeks ahead.
4. **Stock projection:** current stock, plus open orders as they arrive, minus forecast demand. Unmet demand is lost, so stock stops at zero.
5. **Alerts:** raised when projected stock falls below 2 weeks of demand (the safety stock).
   - **Critical (expedite or transfer):** the shortfall comes before a normal order could arrive (6 weeks from the UK warehouse, 8 from the EU one).
   - **High (reorder):** a normal order fixes it, but it must be placed within 2 weeks.
   - **Watch (reorder):** order needed later. The alert gives the order-by week.

## Results
| Check | Result |
| --- | --- |
| Forecast error, last 13 weeks (WAPE) | StockPilot 16.2% vs 66.1% for the brand's current "last 4 weeks" method (measured on in-stock weeks) |
| Alerts today (7 Dec 2026) | 125: 67 Critical, 36 High, 22 Watch |
| Alerts if run 9 weeks earlier (5 Oct 2026) | 95: 29 Critical, 55 High, 11 Watch, with about EUR 350k of reorders flagged in time for Christmas |
| Real stock-outs from 5 Oct to 30 Nov | 26 of 26 product-store pairs were flagged on 5 Oct |

Today's picture is bad because the brand's old method left it short before Christmas. That is the pitch story: run 9 weeks earlier, StockPilot would have asked for those orders in time.

## Files
- `forecast.csv`: 1,300 rows, weekly forecast per store and product for the next 13 weeks
- `alerts.csv`: today's alerts with breach week, shortfall, warehouse, order-by week, quantity and value
- `alerts_as_of_2026-10-05.csv`: the same alerts as they would have looked on 5 Oct 2026
- `backtest.csv`: forecast vs actual demand for the last 13 weeks

## Known limits (fine for a prototype)
- Easter moves each year (5 Apr 2026, 28 Mar 2027), but the forecast matches by calendar week, so Easter products will peak about a week late.
- Safety stock is a flat 2 weeks. A real version would set it per product based on how volatile sales are.
- The 5 Oct check only covers alerts that could be verified by 30 Nov. December alerts can't be checked yet, so some flags may be false alarms.
