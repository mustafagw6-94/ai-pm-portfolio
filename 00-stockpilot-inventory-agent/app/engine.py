"""
StockPilot engine: load data, forecast demand, project stock and raise alerts.

Works the same on the sample data and on real data, as long as the CSV files
have the columns listed in REQUIRED_COLUMNS. See ../HOW_TO_USE_REAL_DATA.md.

How the forecast works (in plain words):
  1. Passengers drive sales. For every product at every store we measure
     "units sold per 1,000 passengers" (the conversion rate).
  2. The conversion rate in the same week last year captures seasonality
     (gifts at Christmas, sun lotion in summer).
  3. Forecast = expected passengers x seasonal conversion rate.
Alerts: start from today's stock, add open orders as they arrive, subtract the
forecast week by week, and flag anything that drops below safety stock.
"""
from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd

HORIZON = 13          # weeks to forecast
SAFETY_WEEKS = 2      # keep at least 2 weeks of demand on the shelf
COVER_WEEKS = 4       # a reorder covers 4 weeks of demand after it lands
SEVERITY_ORDER = {"Critical": 0, "High": 1, "Watch": 2}

# The columns each file must have. Extra columns are ignored.
REQUIRED_COLUMNS = {
    "products": ["sku", "product_name", "category", "unit_cost_eur", "retail_price_eur", "case_pack"],
    "stores": ["store_id", "airport", "retailer", "serving_warehouse"],
    "warehouses": ["warehouse_id", "lead_time_weeks"],
    "weekly_sales_stock": ["week_start", "store_id", "sku", "units_sold", "closing_stock_units"],
    "passenger_traffic": ["week_start", "store_id", "passengers"],
    "purchase_orders": ["store_id", "sku", "order_week", "expected_arrival_week", "quantity"],
}
OPTIONAL_FILES = {"purchase_orders"}   # if missing, we assume no open orders

SAMPLE_DIR = Path(__file__).resolve().parent.parent / "data"


# ---------------------------------------------------------------------------
# Loading and checking data
# ---------------------------------------------------------------------------
def load_folder(folder: Path | str = SAMPLE_DIR) -> dict[str, pd.DataFrame]:
    folder = Path(folder)
    data = {}
    for name in REQUIRED_COLUMNS:
        path = folder / f"{name}.csv"
        if path.exists():
            data[name] = pd.read_csv(path)
    return data


def validate(data: dict[str, pd.DataFrame]) -> list[str]:
    """Return a list of plain-English problems. Empty list = good to go."""
    problems = []
    for name, cols in REQUIRED_COLUMNS.items():
        if name not in data:
            if name not in OPTIONAL_FILES:
                problems.append(f"Missing file: {name}.csv")
            continue
        missing = [c for c in cols if c not in data[name].columns]
        if missing:
            problems.append(f"{name}.csv is missing columns: {', '.join(missing)}")
    if problems:
        return problems
    unknown_stores = set(data["weekly_sales_stock"]["store_id"]) - set(data["stores"]["store_id"])
    if unknown_stores:
        problems.append(f"Sales mention stores not in stores.csv: {sorted(unknown_stores)[:5]}")
    unknown_skus = set(data["weekly_sales_stock"]["sku"]) - set(data["products"]["sku"])
    if unknown_skus:
        problems.append(f"Sales mention SKUs not in products.csv: {sorted(unknown_skus)[:5]}")
    unknown_wh = set(data["stores"]["serving_warehouse"]) - set(data["warehouses"]["warehouse_id"])
    if unknown_wh:
        problems.append(f"stores.csv mentions warehouses not in warehouses.csv: {sorted(unknown_wh)}")
    weeks = pd.to_datetime(data["weekly_sales_stock"]["week_start"]).nunique()
    if weeks < 52:
        problems.append(f"Only {weeks} weeks of sales history. At least 52 are needed for seasonality.")
    return problems


def prepare(data: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    """Parse dates, join lead times and add helper columns."""
    d = {k: v.copy() for k, v in data.items()}
    s = d["weekly_sales_stock"]
    s["week_start"] = pd.to_datetime(s["week_start"])
    t = d["passenger_traffic"]
    t["week_start"] = pd.to_datetime(t["week_start"])
    if "purchase_orders" not in d:
        d["purchase_orders"] = pd.DataFrame(columns=REQUIRED_COLUMNS["purchase_orders"])
    po = d["purchase_orders"]
    po["order_week"] = pd.to_datetime(po["order_week"])
    po["expected_arrival_week"] = pd.to_datetime(po["expected_arrival_week"])

    d["stores"] = d["stores"].merge(d["warehouses"][["warehouse_id", "lead_time_weeks"]],
                                    left_on="serving_warehouse", right_on="warehouse_id", how="left")

    # passengers per sales row (if the sales file doesn't already have them)
    if "passengers" not in s.columns:
        s = s.merge(t[["week_start", "store_id", "passengers"]], on=["week_start", "store_id"], how="left")
    # in weeks the shelf ran empty, sales understate demand: don't learn from them
    s["in_stock"] = s["closing_stock_units"] > 0
    s["rate"] = s["units_sold"] / s["passengers"] * 1000
    s["woy"] = s["week_start"].dt.isocalendar().week.astype(int)
    d["weekly_sales_stock"] = s
    return d


def latest_week(d) -> pd.Timestamp:
    """The first week we don't have sales for yet = 'today' for forecasting."""
    return d["weekly_sales_stock"]["week_start"].max() + pd.Timedelta(weeks=1)


def passenger_outlook(d, start: pd.Timestamp) -> pd.DataFrame:
    """Passengers for the 13 weeks from `start`. Uses the traffic file if it covers
    those weeks; otherwise estimates from the same week last year + 4% growth."""
    t = d["passenger_traffic"]
    weeks = pd.date_range(start, periods=HORIZON, freq="7D")
    rows = []
    for store in d["stores"]["store_id"]:
        st = t[t["store_id"] == store].set_index("week_start")["passengers"]
        for w in weeks:
            if w in st.index:
                rows.append((w, store, st[w]))
            else:
                ly = st[(st.index >= w - pd.Timedelta(weeks=53)) & (st.index <= w - pd.Timedelta(weeks=51))]
                rows.append((w, store, ly.mean() * 1.04 if len(ly) else st.tail(4).mean()))
    return pd.DataFrame(rows, columns=["week_start", "store_id", "passengers"])


# ---------------------------------------------------------------------------
# Forecast
# ---------------------------------------------------------------------------
def forecast(history: pd.DataFrame, future_pax: pd.DataFrame) -> pd.DataFrame:
    """Forecast units per store, SKU and future week, using only `history`."""
    h = history[history["in_stock"]]
    last_year = h[h["week_start"] > h["week_start"].max() - pd.Timedelta(weeks=52)]
    year_avg = last_year.groupby(["store_id", "sku"])["rate"].mean()

    rows = []
    future_weeks = future_pax["week_start"].unique()
    for (store, sku), g in last_year.groupby(["store_id", "sku"]):
        by_woy = g.groupby("woy")["rate"].mean()
        avg = year_avg[(store, sku)]
        for wk in future_weeks:
            woy = pd.Timestamp(wk).isocalendar().week
            # conversion in the same week last year (+/- 1 week)
            near = by_woy.reindex([(woy - 2) % 52 + 1, woy, woy % 52 + 1]).dropna()
            rate = near.mean() if len(near) else avg
            rows.append((store, sku, pd.Timestamp(wk), round(avg, 3), round(rate / avg, 2) if avg else 1.0, rate))
    f = pd.DataFrame(rows, columns=["store_id", "sku", "week_start", "avg_rate_per_1000_pax",
                                    "season_factor", "rate"])
    f = f.merge(future_pax[["week_start", "store_id", "passengers"]], on=["week_start", "store_id"])
    f["forecast_units"] = (f["passengers"] / 1000 * f["rate"]).round(1)
    return f.drop(columns="rate")


def backtest(d) -> dict:
    """Pretend it is 13 weeks ago, forecast, and compare with what was actually sold
    in weeks that were in stock. Also compares with a 'last 4 weeks average' method."""
    s = d["weekly_sales_stock"]
    cutoff = s["week_start"].max() - pd.Timedelta(weeks=HORIZON)
    past, actual = s[s["week_start"] <= cutoff], s[s["week_start"] > cutoff]
    actual = actual[actual["in_stock"]]
    bt = forecast(past, actual[["week_start", "store_id", "passengers"]].drop_duplicates())
    bt = bt.merge(actual[["week_start", "store_id", "sku", "units_sold"]], on=["week_start", "store_id", "sku"])
    naive = past[past["week_start"] > cutoff - pd.Timedelta(weeks=4)].groupby(["store_id", "sku"])["units_sold"].mean()
    bt["naive_units"] = bt.set_index(["store_id", "sku"]).index.map(naive)

    def wape(pred, act):
        return float((abs(pred - act).sum() / act.sum() * 100).round(1))

    return {"stockpilot_error_pct": wape(bt["forecast_units"], bt["units_sold"]),
            "naive_error_pct": wape(bt["naive_units"], bt["units_sold"]),
            "weeks_tested": HORIZON, "rows": bt}


# ---------------------------------------------------------------------------
# Alerts
# ---------------------------------------------------------------------------
def run_alerts(d, as_of: pd.Timestamp | None = None):
    """Forecast and alerts as if today were `as_of`.
    Returns (forecast with projected stock, alerts)."""
    as_of = pd.Timestamp(as_of) if as_of is not None else latest_week(d)
    s = d["weekly_sales_stock"]
    history = s[s["week_start"] < as_of]
    fc = forecast(history, passenger_outlook(d, as_of))
    fc = fc.merge(d["products"][["sku", "product_name", "category"]], on="sku")

    stock_now = history[history["week_start"] == history["week_start"].max()] \
        .set_index(["store_id", "sku"])["closing_stock_units"]
    po = d["purchase_orders"]
    open_po = po[(po["order_week"] < as_of) & (po["expected_arrival_week"] >= as_of)]
    prod = d["products"].set_index("sku")
    store_info = d["stores"].set_index("store_id")

    alerts, projected = [], []
    for (store, sku), g in fc.sort_values("week_start").groupby(["store_id", "sku"]):
        lt = int(store_info.loc[store, "lead_time_weeks"])
        pack = int(prod.loc[sku, "case_pack"])
        arrivals = open_po[(open_po.store_id == store) & (open_po.sku == sku)] \
            .groupby("expected_arrival_week")["quantity"].sum()
        weekly = g["forecast_units"].to_numpy()
        pos = stock_now.get((store, sku), 0)
        flagged_now = reorder_done = False
        for i, row in enumerate(g.itertuples()):
            incoming = arrivals.get(row.week_start, 0)
            # unmet demand in travel retail is lost (the passenger flies away): stock stops at 0
            pos = max(pos + incoming - row.forecast_units, 0)
            safety = SAFETY_WEEKS * weekly[i:i + SAFETY_WEEKS].mean()
            projected.append((store, sku, row.week_start, incoming, round(pos, 1), round(safety, 1)))
            if pos >= safety or reorder_done:
                continue
            base = dict(row=row, week_index=i, pos=pos, safety=safety, lt=lt)
            if i < lt and not flagged_now:
                short = safety - pos
                alerts.append(dict(base, severity="Critical", alert_type="Expedite or transfer",
                                   qty=int(np.ceil(short / pack) * pack), order_by=as_of))
                flagged_now = True
            elif i >= lt:
                window = weekly[i:i + COVER_WEEKS]
                need = window.sum() * COVER_WEEKS / len(window) + safety - pos
                order_by = row.week_start - pd.Timedelta(weeks=lt)
                sev = "High" if order_by <= as_of + pd.Timedelta(weeks=2) else "Watch"
                alerts.append(dict(base, severity=sev, alert_type="Reorder",
                                   qty=int(np.ceil(need / pack) * pack), order_by=order_by))
                reorder_done = True

    proj = pd.DataFrame(projected, columns=["store_id", "sku", "week_start", "incoming_units",
                                            "projected_stock", "safety_stock"])
    fc = fc.merge(proj, on=["store_id", "sku", "week_start"])

    out = []
    for a in alerts:
        r = a["row"]
        out.append({
            "severity": a["severity"], "alert_type": a["alert_type"],
            "store_id": r.store_id, "airport": store_info.loc[r.store_id, "airport"],
            "retailer": store_info.loc[r.store_id, "retailer"], "sku": r.sku,
            "product_name": r.product_name, "category": r.category,
            "stock_now": int(stock_now.get((r.store_id, r.sku), 0)),
            "breach_week": r.week_start.date(), "weeks_until_breach": a["week_index"],
            "projected_stock_at_breach": round(a["pos"]), "safety_stock": round(a["safety"]),
            "runs_out": bool(a["pos"] <= 0),
            "ship_from": store_info.loc[r.store_id, "serving_warehouse"], "lead_time_weeks": a["lt"],
            "order_by_week": a["order_by"].date(), "suggested_order_qty": a["qty"],
            "order_value_eur": int(a["qty"] * prod.loc[r.sku, "unit_cost_eur"]),
        })
    cols = ["severity", "alert_type", "store_id", "airport", "retailer", "sku", "product_name", "category",
            "stock_now", "breach_week", "weeks_until_breach", "projected_stock_at_breach", "safety_stock",
            "runs_out", "ship_from", "lead_time_weeks", "order_by_week", "suggested_order_qty", "order_value_eur"]
    out = pd.DataFrame(out, columns=cols)
    if len(out):
        out = out.sort_values(["severity", "breach_week"],
                              key=lambda c: c.map(SEVERITY_ORDER) if c.name == "severity" else c)
    return fc, out.reset_index(drop=True)


def explain_alert(a: pd.Series) -> str:
    """Plain-English explanation without AI (used when no API key is set)."""
    if a["alert_type"] == "Expedite or transfer":
        return (f"{a['product_name']} at {a['airport']} drops below safety stock in the week of "
                f"{a['breach_week']}, before a normal order from {a['ship_from']} could arrive "
                f"({a['lead_time_weeks']} weeks). Expedite about {a['suggested_order_qty']} units "
                f"or transfer stock from another store.")
    return (f"{a['product_name']} at {a['airport']} drops below safety stock in the week of "
            f"{a['breach_week']}. Order {a['suggested_order_qty']} units from {a['ship_from']} "
            f"by the week of {a['order_by_week']} (about EUR {a['order_value_eur']:,} at cost).")
