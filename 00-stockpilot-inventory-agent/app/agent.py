"""
StockPilot agent: Claude reads the alerts through tools, explains them in plain
English and drafts reorders. It never sends an order: drafts wait for a person.

Needs an Anthropic API key (ANTHROPIC_API_KEY) or `ant auth login`.
"""
from __future__ import annotations

import json
import anthropic
from anthropic import beta_tool
import pandas as pd

MODEL = "claude-opus-5-5"

SYSTEM = """You are StockPilot, an inventory assistant for a brand that sells into European \
travel retail stores (airport shops run by retailers such as WHSmith, Lagardère, Heinemann, Avolta and ARI).

You help a travel retail account manager avoid stock-outs 2 to 3 months ahead. Use the tools to look \
at alerts, forecasts and projected stock before answering; never invent numbers. Explain causes in \
business terms (seasonal peaks such as Christmas, Easter, summer and school holidays, lead times \
from the warehouse, open orders). Keep answers short: lead with what to do, then why.

Severity: Critical = shortfall arrives before a normal order could land, so expedite or transfer \
stock; High = a normal order fixes it but must be placed within 2 weeks; Watch = order later, by \
the order-by week.

When the user asks you to prepare an order, call draft_purchase_order. Drafts are only suggestions \
for a person to approve; say so. Quantities are in units and should be multiples of the case pack.
{data_note}"""


class StockPilotAgent:
    def __init__(self, data: dict, forecast: pd.DataFrame, alerts: pd.DataFrame,
                 as_of: pd.Timestamp, is_sample: bool, api_key: str | None = None):
        self.d, self.fc, self.alerts, self.as_of = data, forecast, alerts, as_of
        self.is_sample = is_sample
        self.drafts: list[dict] = []
        self.client = anthropic.Anthropic(api_key=api_key) if api_key else anthropic.Anthropic()
        self.tools = self._make_tools()

    # ------------------------------------------------------------------ tools
    def _make_tools(self):
        agent = self

        @beta_tool
        def list_alerts(severity: str = "", store_id: str = "", category: str = "", limit: int = 15) -> str:
            """List low-stock alerts, most urgent first.

            Args:
                severity: Optional filter: Critical, High or Watch.
                store_id: Optional store filter, e.g. LHR-T5.
                category: Optional category filter, e.g. Fragrance.
                limit: Maximum rows to return.
            """
            a = agent.alerts
            if severity:
                a = a[a["severity"].str.lower() == severity.lower()]
            if store_id:
                a = a[a["store_id"].str.lower() == store_id.lower()]
            if category:
                a = a[a["category"].str.lower() == category.lower()]
            summary = {"total_matching": len(a),
                       "by_severity": a["severity"].value_counts().to_dict(),
                       "order_value_eur": int(a["order_value_eur"].sum())}
            return json.dumps({"summary": summary,
                               "alerts": a.head(limit).astype(str).to_dict("records")})

        @beta_tool
        def get_product_outlook(store_id: str, sku: str) -> str:
            """Weekly forecast, incoming orders and projected stock for one product at one store,
            plus the same weeks last year.

            Args:
                store_id: Store id, e.g. PMI-MAIN.
                sku: Product SKU, e.g. FR-001.
            """
            f = agent.fc[(agent.fc.store_id == store_id) & (agent.fc.sku == sku)]
            if f.empty:
                return f"No forecast for {store_id} / {sku}. Check the ids with list_stores_and_products."
            s = agent.d["weekly_sales_stock"]
            ly = s[(s.store_id == store_id) & (s.sku == sku) &
                   (s.week_start >= agent.as_of - pd.Timedelta(weeks=52)) &
                   (s.week_start < agent.as_of - pd.Timedelta(weeks=39))]
            cols = ["week_start", "passengers", "season_factor", "forecast_units",
                    "incoming_units", "projected_stock", "safety_stock"]
            return json.dumps({
                "product": f["product_name"].iloc[0],
                "next_13_weeks": f[cols].astype(str).to_dict("records"),
                "same_weeks_last_year": ly[["week_start", "units_sold", "closing_stock_units"]]
                .astype(str).to_dict("records"),
            })

        @beta_tool
        def list_stores_and_products() -> str:
            """List the stores (with retailer, warehouse and lead time) and the products (with case pack)."""
            st = agent.d["stores"][["store_id", "airport", "retailer", "serving_warehouse", "lead_time_weeks"]]
            pr = agent.d["products"][["sku", "product_name", "category", "case_pack", "unit_cost_eur"]]
            return json.dumps({"stores": st.astype(str).to_dict("records"),
                               "products": pr.astype(str).to_dict("records")})

        @beta_tool
        def draft_purchase_order(store_id: str, sku: str, quantity: int, reason: str) -> str:
            """Add a draft reorder to the approval list. This does NOT send anything.

            Args:
                store_id: Store to deliver to.
                sku: Product SKU.
                quantity: Units to order (a multiple of the case pack).
                reason: One sentence on why, for the approver.
            """
            st = agent.d["stores"].set_index("store_id")
            pr = agent.d["products"].set_index("sku")
            if store_id not in st.index or sku not in pr.index:
                return "Unknown store or SKU; nothing drafted."
            pack = int(pr.loc[sku, "case_pack"])
            qty = int(-(-int(quantity) // pack) * pack)
            draft = {"store_id": store_id, "airport": st.loc[store_id, "airport"], "sku": sku,
                     "product_name": pr.loc[sku, "product_name"],
                     "ship_from": st.loc[store_id, "serving_warehouse"], "quantity": qty,
                     "value_eur": int(qty * pr.loc[sku, "unit_cost_eur"]),
                     "reason": reason, "status": "Draft - needs approval"}
            agent.drafts.append(draft)
            return json.dumps({"drafted": draft, "note": "Rounded to case pack" if qty != quantity else ""})

        return [list_alerts, get_product_outlook, list_stores_and_products, draft_purchase_order]

    # ------------------------------------------------------------------- chat
    def ask(self, history: list[dict]) -> str:
        """history = [{"role": "user"/"assistant", "content": "..."}]. Returns the reply text."""
        note = ("\nThe data is SAMPLE DATA invented for a demo; mention that if asked about real brands."
                if self.is_sample else "")
        note += f"\nToday (the first forecast week) is the week of {self.as_of.date()}."
        runner = self.client.beta.messages.tool_runner(
            model=MODEL,
            max_tokens=16000,
            system=SYSTEM.format(data_note=note),
            tools=self.tools,
            messages=history,
            output_config={"effort": "medium"},
            # if the model declines a request, let the API retry on another model automatically
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
            max_iterations=12,
        )
        final = runner.until_done()
        if final.stop_reason == "refusal":
            return "Sorry, I can't help with that request."
        return "".join(b.text for b in final.content if b.type == "text").strip()
