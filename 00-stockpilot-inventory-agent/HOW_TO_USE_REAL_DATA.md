# Using real data in StockPilot

The demo runs on invented data, but nothing in the code is tied to it. To switch to real data, give StockPilot CSV files with the same names and columns as the samples. Extra columns are ignored.

**Two ways to load them:**
- **Upload in the page:** in the sidebar, choose "Upload my own CSV files". Use "Download sample files as a template" to get the right layout, then upload your files. The page lists anything missing or mismatched.
- **Replace the sample folder:** put your files in `data/` with the same names. They will then load by default. Keep a copy of the sample files somewhere else first.

## Files and required columns

| File | Required columns | Where a brand usually gets it |
| --- | --- | --- |
| `products.csv` | `sku`, `product_name`, `category`, `unit_cost_eur`, `retail_price_eur`, `case_pack` | Your product master or price list |
| `stores.csv` | `store_id`, `airport`, `retailer`, `serving_warehouse` | Your list of travel retail doors |
| `warehouses.csv` | `warehouse_id`, `lead_time_weeks` | Supply chain team: weeks from order to shelf |
| `weekly_sales_stock.csv` | `week_start`, `store_id`, `sku`, `units_sold`, `closing_stock_units` | Retailer sell-out and stock reports (WHSmith, Lagardère, Heinemann and others share these with brands weekly) |
| `passenger_traffic.csv` | `week_start`, `store_id`, `passengers` | Airport statistics, or a traffic forecast provider such as ForwardKeys |
| `purchase_orders.csv` (optional) | `store_id`, `sku`, `order_week`, `expected_arrival_week`, `quantity` | Your order system. If missing, StockPilot assumes nothing is on its way. |

## Rules

- **Dates:** `YYYY-MM-DD`, for the Monday of each week.
- **History:** at least 52 weeks of sales, so that last year's seasonality is known. Two years is better.
- **IDs must match:** every `store_id` and `sku` in the sales file must exist in `stores.csv` and `products.csv`, and every `serving_warehouse` must exist in `warehouses.csv`.
- **Future traffic:** if `passenger_traffic.csv` includes weeks after the last sales week, those are used as the outlook. If not, StockPilot uses the same week last year plus 4%.
- **Currency:** columns end in `_eur`, but any single currency works. The labels will just say EUR.

## Settings you may want to change

In `app/engine.py`, at the top:
- `HORIZON = 13`: weeks to forecast
- `SAFETY_WEEKS = 2`: weeks of demand to keep on the shelf
- `COVER_WEEKS = 4`: weeks of demand a reorder should cover after it lands

## Before showing real data to anyone

Retailer sell-out data is usually confidential under your trading terms. Check that you're allowed to use it, and remove the AI key from the sidebar if you don't want the data sent to the Claude API.
