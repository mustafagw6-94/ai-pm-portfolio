"""
StockPilot demo page.  Run:  streamlit run app.py
"""
from __future__ import annotations

import io
import os
import zipfile

import pandas as pd
import streamlit as st

import engine

st.set_page_config(page_title="StockPilot", page_icon="📦", layout="wide")


# ---------------------------------------------------------------------------
# Data source
# ---------------------------------------------------------------------------
@st.cache_data
def sample_zip() -> bytes:
    """All sample CSVs in one zip, to use as a template for real data."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for name in engine.REQUIRED_COLUMNS:
            z.write(engine.SAMPLE_DIR / f"{name}.csv", f"{name}.csv")
    return buf.getvalue()


st.sidebar.title("📦 StockPilot")
source = st.sidebar.radio("Data", ["Sample data (invented)", "Upload my own CSV files"])
is_sample = source.startswith("Sample")

if is_sample:
    raw = engine.load_folder()
else:
    st.sidebar.caption("Upload files with the same columns as the sample. "
                       "purchase_orders.csv is optional.")
    st.sidebar.download_button("Download sample files as a template", sample_zip(),
                               "stockpilot_template.zip")
    files = st.sidebar.file_uploader("CSV files", type="csv", accept_multiple_files=True)
    raw = {}
    for f in files or []:
        name = f.name.rsplit(".", 1)[0]
        if name in engine.REQUIRED_COLUMNS:
            raw[name] = pd.read_csv(f)

problems = engine.validate(raw)
if problems:
    st.title("StockPilot")
    st.warning("The data isn't ready yet:\n\n" + "\n".join(f"- {p}" for p in problems))
    st.stop()


@st.cache_data(show_spinner="Forecasting...")
def compute(raw_csvs: dict[str, str], as_of: str | None):
    d = engine.prepare({k: pd.read_csv(io.StringIO(v)) for k, v in raw_csvs.items()})
    fc, alerts = engine.run_alerts(d, pd.Timestamp(as_of) if as_of else None)
    bt = engine.backtest(d)
    return d, fc, alerts, {k: v for k, v in bt.items() if k != "rows"}


raw_csvs = {k: v.to_csv(index=False) for k, v in raw.items()}
weeks = sorted(pd.to_datetime(raw["weekly_sales_stock"]["week_start"]).unique())
latest = weeks[-1] + pd.Timedelta(weeks=1)
options = [latest] + [w for w in reversed(weeks[-20:])]
as_of = st.sidebar.selectbox(
    "Run as if today were", options, format_func=lambda w: f"{w:%d %b %Y}" + (" (latest)" if w == latest else ""),
    help="Pick an earlier week to see what StockPilot would have warned about back then.")
d, fc, alerts, bt = compute(raw_csvs, str(as_of.date()))

api_key = st.sidebar.text_input("Anthropic API key (for the AI assistant)", type="password",
                                value=os.environ.get("ANTHROPIC_API_KEY", ""))

# ---------------------------------------------------------------------------
# Header
# ---------------------------------------------------------------------------
st.title("StockPilot")
st.caption("Low-stock alerts for travel retail, 13 weeks ahead")
if is_sample:
    st.info("**Sample data.** Every product, sale and stock figure here is invented for this demo. "
            "Store and retailer names are used only to make the scenario realistic.", icon="ℹ️")

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Critical", int((alerts.severity == "Critical").sum()), help="Shortfall before a normal order could land")
c2.metric("High", int((alerts.severity == "High").sum()), help="Order within 2 weeks")
c3.metric("Watch", int((alerts.severity == "Watch").sum()), help="Order later, by the order-by week")
c4.metric("Reorders suggested", f"€{alerts.order_value_eur.sum():,.0f}", help="At cost")
c5.metric("Forecast error", f"{bt['stockpilot_error_pct']}%",
          delta=f"{bt['stockpilot_error_pct'] - bt['naive_error_pct']:.0f} pts vs last-4-weeks method",
          delta_color="inverse", help="Weighted error over the last 13 weeks of history")

tab_alerts, tab_product, tab_ask, tab_drafts = st.tabs(
    ["🚨 Alerts", "📈 Product view", "💬 Ask StockPilot", "📝 Draft orders"])

# ---------------------------------------------------------------------------
# Alerts
# ---------------------------------------------------------------------------
with tab_alerts:
    f1, f2, f3 = st.columns(3)
    sev = f1.multiselect("Severity", ["Critical", "High", "Watch"], default=["Critical", "High", "Watch"])
    stores = f2.multiselect("Store", sorted(alerts.airport.unique()))
    cats = f3.multiselect("Category", sorted(alerts.category.unique()))
    view = alerts[alerts.severity.isin(sev)]
    if stores:
        view = view[view.airport.isin(stores)]
    if cats:
        view = view[view.category.isin(cats)]
    st.dataframe(view[["severity", "alert_type", "airport", "retailer", "product_name", "stock_now",
                       "breach_week", "order_by_week", "suggested_order_qty", "order_value_eur", "ship_from"]],
                 hide_index=True, width="stretch")
    st.download_button("Download alerts (CSV)", view.to_csv(index=False), "stockpilot_alerts.csv")
    if len(view):
        st.markdown("**What the top alerts mean**")
        for _, a in view.head(5).iterrows():
            st.markdown(f"- **{a.severity}:** {engine.explain_alert(a)}")

# ---------------------------------------------------------------------------
# Product view
# ---------------------------------------------------------------------------
with tab_product:
    p1, p2 = st.columns(2)
    store_names = d["stores"].set_index("store_id")["airport"].to_dict()
    store_id = p1.selectbox("Store", list(store_names), format_func=store_names.get)
    prod_names = d["products"].set_index("sku")["product_name"].to_dict()
    sku = p2.selectbox("Product", list(prod_names), format_func=prod_names.get)

    hist = d["weekly_sales_stock"]
    hist = hist[(hist.store_id == store_id) & (hist.sku == sku) & (hist.week_start < as_of)].tail(52)
    fut = fc[(fc.store_id == store_id) & (fc.sku == sku)]
    chart = pd.concat([
        hist.set_index("week_start")[["units_sold", "closing_stock_units"]]
        .rename(columns={"units_sold": "Sold", "closing_stock_units": "Stock"}),
        fut.set_index("week_start")[["forecast_units", "projected_stock", "safety_stock"]]
        .rename(columns={"forecast_units": "Forecast", "projected_stock": "Projected stock",
                         "safety_stock": "Safety stock"}),
    ])
    st.line_chart(chart, height=380)
    st.caption("Left of the gap: last 52 weeks of sales and stock. Right: 13-week forecast and projected stock.")
    row = alerts[(alerts.store_id == store_id) & (alerts.sku == sku)]
    if len(row):
        for _, a in row.iterrows():
            st.warning(f"**{a.severity}:** {engine.explain_alert(a)}")
    else:
        st.success("No alert: projected stock stays above safety stock for 13 weeks.")

# ---------------------------------------------------------------------------
# Ask StockPilot (Claude)
# ---------------------------------------------------------------------------
if "chat" not in st.session_state:
    st.session_state.chat = []
if "drafts" not in st.session_state:
    st.session_state.drafts = []

with tab_ask:
    if not api_key:
        st.info("Add an Anthropic API key in the sidebar to chat with the AI assistant. "
                "The alerts and product view work without it.")
    else:
        from agent import StockPilotAgent

        agent = StockPilotAgent(d, fc, alerts, as_of, is_sample, api_key)
        q1, q2, q3 = st.columns(3)
        preset = None
        if q1.button("Brief me on this week's priorities"):
            preset = "Give me a short briefing on the most urgent alerts and what I should do this week."
        if q2.button("Which store is most at risk, and why?"):
            preset = "Which store is most at risk over the next 13 weeks, and why?"
        if q3.button("Draft the High-priority reorders"):
            preset = "Draft purchase orders for all High-severity alerts, then summarise them."

        for m in st.session_state.chat:
            st.chat_message(m["role"]).markdown(m["content"])
        prompt = st.chat_input("Ask about stock, alerts or orders...") or preset
        if prompt:
            st.session_state.chat.append({"role": "user", "content": prompt})
            st.chat_message("user").markdown(prompt)
            with st.chat_message("assistant"), st.spinner("Checking the data..."):
                try:
                    reply = agent.ask(st.session_state.chat)
                except Exception as e:  # show a readable error instead of crashing the demo
                    reply = f"Sorry, the AI call failed: {e}"
                st.markdown(reply)
            st.session_state.chat.append({"role": "assistant", "content": reply})
            st.session_state.drafts.extend(agent.drafts)
            if agent.drafts:
                st.success(f"{len(agent.drafts)} draft order(s) added to the Draft orders tab.")

# ---------------------------------------------------------------------------
# Draft orders
# ---------------------------------------------------------------------------
with tab_drafts:
    st.caption("Orders drafted by the assistant. Nothing is sent: review, edit and export.")
    if st.button("Add all High alerts as drafts (no AI)"):
        for _, a in alerts[alerts.severity == "High"].iterrows():
            st.session_state.drafts.append({
                "store_id": a.store_id, "airport": a.airport, "sku": a.sku, "product_name": a.product_name,
                "ship_from": a.ship_from, "quantity": a.suggested_order_qty, "value_eur": a.order_value_eur,
                "reason": engine.explain_alert(a), "status": "Draft - needs approval"})
    if st.session_state.drafts:
        edited = st.data_editor(pd.DataFrame(st.session_state.drafts), hide_index=True,
                                width="stretch", num_rows="dynamic")
        st.download_button("Export drafts (CSV)", edited.to_csv(index=False), "stockpilot_draft_orders.csv")
        if st.button("Clear drafts"):
            st.session_state.drafts = []
            st.rerun()
    else:
        st.write("No drafts yet.")
