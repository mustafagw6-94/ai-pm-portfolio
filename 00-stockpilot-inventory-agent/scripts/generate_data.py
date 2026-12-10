"""
StockPilot demo data generator.

Creates realistic (but fake) weekly data for a fragrance, beauty, drinks and
confectionery brand that sells into 5 European airport stores.

Run:  python generate_data.py
Output: CSV files in ../data/

Everything is driven by a fixed random seed, so you get the same data each run.
Change SEED, the product list or the stores below to experiment.
"""
from pathlib import Path
import numpy as np
import pandas as pd

SEED = 42
rng = np.random.default_rng(SEED)
OUT = Path(__file__).resolve().parent.parent / "data"
OUT.mkdir(exist_ok=True)

# ---------------------------------------------------------------------------
# 1. Calendar: 104 weeks of history (Mondays), ending the week before today
# ---------------------------------------------------------------------------
weeks = pd.date_range("2024-12-09", periods=104, freq="W-MON")
FORECAST_START = weeks[-1] + pd.Timedelta(weeks=1)   # first future week

EASTER = {2024: "2024-03-31", 2025: "2025-04-20", 2026: "2026-04-05", 2027: "2027-03-28"}

# ---------------------------------------------------------------------------
# 2. Stores: one per airport, each run by a real European travel retailer.
#    'profile' sets how seasonal the airport is.
# ---------------------------------------------------------------------------
stores = pd.DataFrame([
    # store_id, airport, city, country, retailer, weekly passengers (avg), profile, warehouse
    ("LHR-T5", "London Heathrow T5", "London", "UK", "WHSmith", 300_000, "hub", "WH-UK"),
    ("CDG-2E", "Paris Charles de Gaulle T2E", "Paris", "France", "Lagardère Travel Retail", 260_000, "hub", "WH-EU"),
    ("FRA-T1", "Frankfurt T1", "Frankfurt", "Germany", "Gebr. Heinemann", 240_000, "hub", "WH-EU"),
    ("PMI-MAIN", "Palma de Mallorca", "Palma", "Spain", "Avolta", 150_000, "leisure", "WH-EU"),
    ("DUB-T2", "Dublin T2", "Dublin", "Ireland", "ARI (Aer Rianta International)", 110_000, "mixed", "WH-UK"),
], columns=["store_id", "airport", "city", "country", "retailer",
            "avg_weekly_passengers", "seasonality_profile", "serving_warehouse"])

warehouses = pd.DataFrame([
    ("WH-UK", "UK distribution centre", "Northampton, UK", 6, "LHR-T5, DUB-T2"),
    ("WH-EU", "EU distribution centre", "Venlo, Netherlands", 8, "CDG-2E, FRA-T1, PMI-MAIN"),
], columns=["warehouse_id", "name", "location", "lead_time_weeks", "serves_stores"])

# ---------------------------------------------------------------------------
# 3. Products: 20 SKUs across 4 categories
#    base_rate = units sold per 10,000 passengers in a normal week at a hub
#    xmas / summer = extra uplift for that category in those peaks
# ---------------------------------------------------------------------------
products = pd.DataFrame([
    # sku, name, category, unit_cost_eur, retail_price_eur, case_pack, base_rate, xmas_uplift, summer_uplift
    ("FR-001", "Eau de Parfum Rose 50ml", "Fragrance", 38, 89, 6, 1.6, 0.9, 0.2),
    ("FR-002", "Eau de Toilette Citrus 100ml", "Fragrance", 32, 75, 6, 1.9, 0.7, 0.4),
    ("FR-003", "Eau de Parfum Oud 75ml", "Fragrance", 55, 135, 6, 0.8, 1.0, 0.1),
    ("FR-004", "Men's Aftershave Cedar 100ml", "Fragrance", 29, 68, 6, 1.4, 0.8, 0.2),
    ("FR-005", "Fragrance Travel Set 3x10ml", "Fragrance", 18, 45, 12, 2.4, 0.6, 0.5),
    ("BE-001", "Hydrating Face Cream 50ml", "Beauty", 21, 52, 12, 1.3, 0.5, 0.3),
    ("BE-002", "Lipstick Duo Gift Set", "Beauty", 14, 36, 12, 1.7, 1.1, 0.2),
    ("BE-003", "SPF50 Sun Lotion 200ml", "Beauty", 9, 24, 12, 1.0, -0.4, 1.8),
    ("BE-004", "Mascara Volume Black", "Beauty", 8, 26, 24, 2.2, 0.4, 0.3),
    ("BE-005", "Skincare Travel Kit", "Beauty", 16, 39, 12, 1.5, 0.5, 0.6),
    ("LQ-001", "Single Malt Whisky 1L", "Liquor", 31, 69, 6, 1.8, 0.9, 0.1),
    ("LQ-002", "London Dry Gin 1L", "Liquor", 17, 39, 6, 2.0, 0.6, 0.5),
    ("LQ-003", "Champagne Brut 75cl", "Liquor", 24, 55, 6, 1.2, 1.4, 0.2),
    ("LQ-004", "Premium Vodka 1L", "Liquor", 15, 35, 6, 1.6, 0.6, 0.3),
    ("LQ-005", "Aperitivo Spritz 1L", "Liquor", 10, 24, 6, 1.1, -0.2, 1.2),
    ("CO-001", "Milk Chocolate Bar 400g", "Confectionery", 4, 12, 24, 5.0, 0.7, 0.3),
    ("CO-002", "Assorted Pralines 250g", "Confectionery", 7, 19, 12, 3.2, 1.3, 0.1),
    ("CO-003", "Swiss Nougat Bar 360g", "Confectionery", 4, 11, 24, 4.4, 0.6, 0.4),
    ("CO-004", "Gummy Bears Travel Tub 1kg", "Confectionery", 5, 14, 12, 2.6, 0.4, 0.8),
    ("CO-005", "Easter Chocolate Egg 300g", "Confectionery", 5, 16, 12, 0.3, 0.0, 0.0),
], columns=["sku", "product_name", "category", "unit_cost_eur", "retail_price_eur",
            "case_pack", "base_rate", "xmas_uplift", "summer_uplift"])

# ---------------------------------------------------------------------------
# 4. Seasonality helpers
# ---------------------------------------------------------------------------
def traffic_index(week_start: pd.Timestamp, profile: str) -> float:
    """Passenger traffic vs an average week (1.0 = average)."""
    doy = week_start.dayofyear
    # smooth summer wave peaking early August
    summer = np.exp(-((doy - 215) / 35) ** 2)
    strength = {"hub": 0.35, "mixed": 0.55, "leisure": 1.6}[profile]
    idx = 0.85 + strength * summer
    # winter low for leisure airports (Nov to Feb)
    if profile == "leisure" and (week_start.month in (11, 12, 1, 2)):
        idx *= 0.45
    # Christmas / New Year travel
    if (week_start.month == 12 and week_start.day >= 15) or (week_start.month == 1 and week_start.day <= 5):
        idx *= 1.15 if profile != "leisure" else 1.3
    # Easter holidays (week before and after Easter Sunday)
    easter = pd.Timestamp(EASTER[week_start.year])
    if abs((week_start - easter).days) <= 10:
        idx *= 1.20 if profile != "leisure" else 1.6
    # UK/EU school half-terms (late Feb, late May, late Oct)
    if (week_start.month, week_start.day // 7) in [(2, 2), (5, 3), (10, 3)]:
        idx *= 1.10
    return idx


def product_season(week_start: pd.Timestamp, prod) -> float:
    """Extra demand on top of traffic for this product (gifting, sun, Easter)."""
    m, d = week_start.month, week_start.day
    f = 1.0
    if (m == 11 and d >= 15) or m == 12:           # Christmas gifting season
        f *= 1 + prod.xmas_uplift
    if m in (6, 7, 8):                              # summer
        f *= 1 + prod.summer_uplift
    if prod.sku == "CO-005":                        # Easter egg: only sells near Easter
        easter = pd.Timestamp(EASTER[week_start.year])
        gap = (easter - week_start).days
        f *= 18.0 if 0 <= gap <= 42 else 0.05
    return max(f, 0.05)

# ---------------------------------------------------------------------------
# 5. Weekly passenger traffic (history + 13-week outlook, like a ForwardKeys feed)
# ---------------------------------------------------------------------------
future_weeks = pd.date_range(FORECAST_START, periods=13, freq="W-MON")
traffic_rows = []
for s in stores.itertuples():
    for w in weeks.append(future_weeks):
        idx = traffic_index(w, s.seasonality_profile)
        growth = 1 + 0.04 * (w - weeks[0]).days / 365          # +4% a year
        noise = rng.normal(1, 0.03)
        pax = int(s.avg_weekly_passengers * idx * growth * noise)
        traffic_rows.append((w.date(), s.store_id, pax, "actual" if w < FORECAST_START else "outlook"))
traffic = pd.DataFrame(traffic_rows, columns=["week_start", "store_id", "passengers", "type"])
pax_lookup = traffic.set_index(["week_start", "store_id"])["passengers"]

# ---------------------------------------------------------------------------
# 6. Simulate sales and stock week by week, with a simple (imperfect) reorder
#    policy. The policy deliberately ignores seasonality, so stock-outs happen
#    before peaks. That is the problem StockPilot will solve.
# ---------------------------------------------------------------------------
lead = warehouses.set_index("warehouse_id")["lead_time_weeks"].to_dict()
sales_rows, order_rows = [], []

for s in stores.itertuples():
    lt = lead[s.serving_warehouse]
    store_scale = {"hub": 1.0, "mixed": 0.9, "leisure": 1.1}[s.seasonality_profile]
    for p in products.itertuples():
        avg_weekly = p.base_rate * s.avg_weekly_passengers / 10_000 * store_scale
        on_hand = int(avg_weekly * (lt + 4))
        pipeline = {}                                   # arrival week index -> units
        for i, w in enumerate(weeks):
            arrived = pipeline.pop(i, 0)
            on_hand += arrived
            pax = pax_lookup[(w.date(), s.store_id)]
            demand_mean = p.base_rate * pax / 10_000 * store_scale * product_season(w, p)
            demand = int(rng.poisson(max(demand_mean, 0.1)))
            sold = min(demand, on_hand)
            lost = demand - sold
            on_hand -= sold
            # naive policy: reorder up to (lead time + 3 weeks) of the last 4 weeks' average sales
            recent = [r[5] for r in sales_rows[-4:] if r[1] == s.store_id and r[2] == p.sku]
            run_rate = np.mean(recent) if recent else avg_weekly
            on_order = sum(pipeline.values())
            target = run_rate * (lt + 3)
            if on_hand + on_order < run_rate * (lt + 1):
                qty = int(np.ceil(max(target - on_hand - on_order, 0) / p.case_pack) * p.case_pack)
                if qty > 0:
                    pipeline[i + lt] = pipeline.get(i + lt, 0) + qty
                    order_rows.append((f"PO-{len(order_rows)+1:05d}", s.store_id, p.sku, s.serving_warehouse,
                                       w.date(), (w + pd.Timedelta(weeks=lt)).date(), qty))
            sales_rows.append((w.date(), s.store_id, p.sku, pax, demand, sold, lost, arrived, on_hand,
                               round(sold * p.retail_price_eur, 2)))

sales = pd.DataFrame(sales_rows, columns=[
    "week_start", "store_id", "sku", "passengers", "demand_units", "units_sold",
    "lost_sales_units", "units_received", "closing_stock_units", "revenue_eur"])

orders = pd.DataFrame(order_rows, columns=[
    "po_number", "store_id", "sku", "warehouse_id", "order_week", "expected_arrival_week", "quantity"])
orders["status"] = np.where(pd.to_datetime(orders["expected_arrival_week"]) >= FORECAST_START,
                            "open", "delivered")

# ---------------------------------------------------------------------------
# 7. Save
# ---------------------------------------------------------------------------
products.to_csv(OUT / "products.csv", index=False)
stores.to_csv(OUT / "stores.csv", index=False)
warehouses.to_csv(OUT / "warehouses.csv", index=False)
traffic.to_csv(OUT / "passenger_traffic.csv", index=False)
sales.to_csv(OUT / "weekly_sales_stock.csv", index=False)
orders.to_csv(OUT / "purchase_orders.csv", index=False)

print(f"History: {weeks[0].date()} to {weeks[-1].date()} ({len(weeks)} weeks)")
print(f"Forecast window starts: {FORECAST_START.date()}")
for f in sorted(OUT.glob("*.csv")):
    print(f"  {f.name}: {sum(1 for _ in open(f)) - 1} rows")
