"""
StockPilot step 2 as a command-line script. The logic lives in ../app/engine.py
(shared with the demo page). Run:  python forecast_and_alerts.py
Writes ../output/forecast.csv, alerts.csv and alerts_as_of_<date>.csv
"""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "app"))
import engine  # noqa: E402

OUT = ROOT / "output"
OUT.mkdir(exist_ok=True)

d = engine.prepare(engine.load_folder())
bt = engine.backtest(d)
today = engine.latest_week(d)
fc, alerts = engine.run_alerts(d, today)
fc.to_csv(OUT / "forecast.csv", index=False)
alerts.to_csv(OUT / "alerts.csv", index=False)
early = today - pd.Timedelta(weeks=9)
_, early_alerts = engine.run_alerts(d, early)
early_alerts.to_csv(OUT / f"alerts_as_of_{early.date()}.csv", index=False)
bt["rows"].to_csv(OUT / "backtest.csv", index=False)

print(f"Backtest: StockPilot error {bt['stockpilot_error_pct']}% vs last-4-weeks method {bt['naive_error_pct']}%")
for label, a in [(f"Today ({today.date()})", alerts), (f"{early.date()}", early_alerts)]:
    print(f"{label}: {len(a)} alerts -> {a['severity'].value_counts().to_dict()}")
