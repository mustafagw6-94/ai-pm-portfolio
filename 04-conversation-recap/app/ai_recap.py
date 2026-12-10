"""
AI prototype: Claude writes a short structured recap of each call for the CRM.

Needs Anthropic credentials: run `ant auth login` or set ANTHROPIC_API_KEY.
Without credentials the app uses the saved recaps in output/ai_recaps.csv.

Run on every call:  python app/ai_recap.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
MODEL = "claude-opus-5-5"   # cheaper option to compare: "claude-haiku-5-5"

SYSTEM_PROMPT = """You write after-call notes for Harbour Home Insurance agents. The note goes into \
the customer record, and the next agent will act on it without listening to the call.

Write at most 80 words in exactly this shape:
Issue: why the customer called, in one sentence.
Details: policy number, claim reference, amounts, dates, addresses that matter.
Agreed: what was decided on the call.
Follow-up: who does what next, and by when.

Rules:
- Only include facts said in the call. Never guess a date, amount or name that was not said.
- If a detail was changed during the call (a corrected date, a rejected offer), give only the final value.
- Copy reference numbers, amounts and dates exactly as said.
- Leave out greetings, small talk and apologies.
"""


def recap(client, transcript: str, model: str = MODEL) -> str:
    response = client.messages.create(
        model=model,
        max_tokens=400,
        system=SYSTEM_PROMPT,
        output_config={"effort": "low"},
        messages=[{"role": "user", "content": "Call transcript:\n\n" + transcript}],
    )
    if response.stop_reason == "refusal":
        raise RuntimeError("Claude declined this call; write the note by hand.")
    return next(b.text for b in response.content if b.type == "text").strip()


if __name__ == "__main__":
    import anthropic

    client = anthropic.Anthropic()
    calls = pd.read_csv(ROOT / "data" / "calls.csv")
    out = []
    for r in calls.itertuples():
        out.append({"call_id": r.call_id, "ai_recap": recap(client, r.transcript)})
        print(f"  {r.call_id} done", file=sys.stderr)
    pd.DataFrame(out).to_csv(ROOT / "output" / "ai_recaps.csv", index=False)
    print("Saved output/ai_recaps.csv")
