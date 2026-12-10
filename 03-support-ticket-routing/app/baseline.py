"""
Baseline: the way most help desks route tickets today, with keyword rules
(Zendesk-style "triggers"). Rules are checked in order and the first match wins.
No match -> "triage", a shared inbox where a person reads and sorts the ticket.

Escalation ("needs a human now"): flag the ticket if it contains any alarm word.

Free, instant and easy to explain ("it contained the word 'refund'"), which is
exactly why it is the bar the AI has to beat.
"""
from __future__ import annotations

import re

import pandas as pd

# Order matters: the first rule that matches wins.
RULES = [
    ("cancellations", ["cancel", "leave", "leaving", "terminat", "switching", "close my account"]),
    ("billing", ["bill", "charge", "refund", "payment", "invoice", "price", "direct debit", "paid"]),
    ("tech_support", ["internet", "wifi", "wi-fi", "router", "slow", "speed", "connection",
                      "connect", "dropping", "buffer", "down"]),
    ("orders_install", ["engineer", "deliver", "order", "install", "upgrade", "appointment", "parcel"]),
    ("account", ["log in", "login", "password", "email", "address", "account", "details", "app"]),
]
ALARM_WORDS = ["ombudsman", "solicitor", "lawyer", "legal", "ofcom", "complaint", "urgent",
               "emergency", "fire", "burning", "hacked", "fraud", "disabled", "vulnerable"]


def _has(text: str, word: str) -> bool:
    return re.search(r"\b" + re.escape(word), text) is not None


def baseline_queue(text: str) -> str:
    t = text.lower()
    for queue, words in RULES:
        if any(_has(t, w) for w in words):
            return queue
    return "triage"


def baseline_needs_human(text: str) -> bool:
    t = text.lower()
    return any(_has(t, w) for w in ALARM_WORDS)


def run_baseline(tickets: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame({
        "ticket_id": tickets.ticket_id,
        "base_queue": [baseline_queue(t) for t in tickets.text],
        "base_needs_human": [baseline_needs_human(t) for t in tickets.text],
    })
