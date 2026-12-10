"""
Generate support tickets for Kitewire, a FICTIONAL home broadband provider.

Why synthetic: every ticket has a planted correct queue and a planted "needs a
human now" flag, so the rule-based router and the AI router can be scored
automatically and fairly.

Two files of tickets:
  history  - 900 tickets from last quarter, already sorted by the support team.
             The AI router learns from these (this is what a real team would have).
  new      - 320 tickets from this month that neither method has seen.
             About a third use phrasings that never appear in the history
             ("new_phrasing"), to test whether the AI copes with new wording.

Ticket kinds (case_type in the answer key):
  plain        - one clear issue, usually with the obvious words
  indirect     - one issue described without the obvious words ("the box in the hall is blinking")
  multi_issue  - two topics; the correct queue is the one that must act first
  trap         - contains a word that points the wrong way ("bill" in a delivery question)
  escalation   - must reach a senior person now: vulnerable customer, safety risk,
                 legal or regulator threat, account security, or repeated failures

Run:  python scripts/generate_data.py
Out:  data/history_tickets.csv   past tickets with the queue the team chose and the human flag
      data/new_tickets.csv       this month's tickets, as they arrive (no answers)
      data/gold_labels.csv       answer key for the new tickets
"""
from __future__ import annotations

import random
from pathlib import Path

import pandas as pd

SEED = 7
ROOT = Path(__file__).resolve().parents[1]

QUEUES = ["billing", "tech_support", "account", "cancellations", "orders_install"]

FILL = {
    "month": ["January", "February", "March", "April", "May", "June", "July", "August",
              "September", "October", "November"],
    "price": ["38.50", "42", "45.99", "51", "29.99", "64"],
    "n": ["3", "4", "5", "8", "12", "2"],
    "day": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"],
    "date": ["1st", "3rd", "5th", "12th", "15th", "28th"],
    "town": ["Leeds", "Bristol", "Norwich", "Cardiff", "York", "Derby"],
    "country": ["Spain", "Canada", "Australia", "Portugal"],
    "speed": ["500 Mbps", "900 Mbps", "Full Fibre 300", "1 Gig"],
    "device": ["laptop", "PS5", "smart TV", "work computer", "tablet"],
}

# Each queue: templates split into "seen" (also used for history) and "new" (only in this month's tickets).
T = {
    "billing": {
        "plain_seen": [
            "I was charged twice for my {month} bill.",
            "My bill is much higher than usual this month, can you explain why?",
            "Can I get a refund for the {n} days I had no service?",
            "Please update my payment card, the direct debit failed.",
            "Why has my monthly price gone up to £{price}?",
            "Could you send me a copy of my invoice for {month}?",
            "I think there is a mistake on my bill, there is an extra charge of £{price}.",
        ],
        "plain_new": [
            "There is a late payment fee on my bill but I paid on time.",
            "I need a VAT invoice for my home office expenses.",
        ],
        "indirect_seen": [
            "You took £{price} from my account on the {date} and again on the {date}.",
            "The amount that came out of my bank is not what I signed up for.",
            "My bank says the payment bounced, what do I do now?",
        ],
        "indirect_new": [
            "Money left my account but I thought this month was free with the offer.",
            "Where can I download the paperwork showing what I paid last {month}?",
            "My statement says Kitewire twice this month, is that right?",
        ],
    },
    "tech_support": {
        "plain_seen": [
            "My internet keeps dropping every evening.",
            "Wifi is really slow, only {n} Mbps on a speed test.",
            "The router has a red light and there is no internet.",
            "I can't connect my {device} to the wifi.",
            "The connection drops whenever it rains.",
            "Internet has been down since this morning.",
            "Speeds are nowhere near the 500 Mbps I pay for.",
        ],
        "plain_new": [
            "The wifi signal doesn't reach my upstairs bedroom.",
            "I keep getting a DNS error on every website.",
        ],
        "indirect_seen": [
            "Netflix buffers constantly after 7pm.",
            "The little box in the hall is blinking orange.",
            "Nothing loads on any device since {day}.",
        ],
        "indirect_new": [
            "My video calls freeze and people say I sound like a robot.",
            "The kids' online games lag so badly they can't play.",
            "Pages just spin forever and then time out.",
        ],
    },
    "account": {
        "plain_seen": [
            "I can't log in to my account.",
            "How do I change the email address on my account?",
            "I forgot my password and the reset email never arrives.",
            "Please add my partner as an account holder.",
            "I'm moving house, how do I update my address?",
            "Can you change the phone number on my account?",
        ],
        "plain_new": [
            "I want to set up two-step verification on my login.",
            "How do I change who gets the marketing emails?",
        ],
        "indirect_seen": [
            "The app keeps saying my details are wrong.",
            "I got married and my surname has changed.",
            "We are relocating to {town} next month, can the service come with us?",
        ],
        "indirect_new": [
            "My daughter needs to be able to sort things out for me while I'm in hospital.",
            "The website doesn't recognise me any more.",
            "I need to put the contract into my name now my flatmate has left.",
        ],
    },
    "cancellations": {
        "plain_seen": [
            "I want to cancel my contract.",
            "Please cancel my broadband at the end of the month.",
            "How much is the early termination fee if I leave?",
            "I'm switching to another provider, please close my account.",
            "Please cancel my TV add-on.",
            "I'd like to end my contract when it finishes in {month}.",
        ],
        "plain_new": [
            "Can you give me my cancellation date in writing?",
            "I want to stop the Kitewire service at my old flat.",
        ],
        "indirect_seen": [
            "I've found a cheaper deal elsewhere and want to leave.",
            "We're emigrating to {country} so we won't need you any more.",
            "What do I need to send back when I leave?",
        ],
        "indirect_new": [
            "I no longer need the service after {month}.",
            "My new place already has fibre from someone else so I'm done with Kitewire.",
            "Honestly I'm going elsewhere, how do I stop paying you?",
        ],
    },
    "orders_install": {
        "plain_seen": [
            "When will my new router be delivered?",
            "The engineer didn't turn up for my installation appointment.",
            "I'd like to upgrade to the {speed} package.",
            "Can I reschedule my installation?",
            "My order hasn't arrived yet.",
            "I want to order the TV add-on.",
        ],
        "plain_new": [
            "Can I add a wifi booster to my order?",
            "What time slot is my installation on {day}?",
        ],
        "indirect_seen": [
            "Nobody came on {day} even though I took the day off work.",
            "The parcel tracking hasn't moved for a week.",
            "I've just moved in and want to get connected.",
        ],
        "indirect_new": [
            "Is the faster fibre available at my postcode yet?",
            "The van never showed up and nobody called me.",
            "I'd like something quicker than what I have now, what are my options?",
        ],
    },
}

# Multi-issue: (text, correct queue). Rule: route to the team that must act first.
MULTI_SEEN = [
    ("My internet has been down for {n} days and I still got charged the full price, please fix it.", "tech_support"),
    ("The engineer never came and now I've been billed for the installation.", "orders_install"),
    ("I want to leave, but first I need a refund for the double charge in {month}.", "billing"),
    ("Can't log in to pay my bill.", "account"),
]
MULTI_NEW = [
    ("I'm moving to {town}; please cancel the old line and tell me if you cover the new address.", "cancellations"),
    ("My wifi is slow and I'm thinking of upgrading, but first can you check the line?", "tech_support"),
    ("Your app won't let me in so I can't see why my bill went up.", "account"),
    ("The router you sent is dead on arrival, please send a new one.", "orders_install"),
]
# Traps: a strong word for one queue inside a ticket that belongs to another.
TRAP_SEEN = [
    ("My bill shows a charge for the router delivery but the router never arrived.", "orders_install"),
    ("I'd like to cancel my engineer appointment and pick a new date.", "orders_install"),
    ("The router is fine, it's the amount on my invoice that's wrong.", "billing"),
    ("I don't want to cancel, I just need to update my payment details.", "billing"),
]
TRAP_NEW = [
    ("Not a technical problem: I just need to change the account password.", "account"),
    ("The internet is fine, I'd just like to know my contract end date before I leave.", "cancellations"),
    ("No complaints about the speed, I only want to change the email on my account.", "account"),
    ("Please don't cancel anything, I want to add the {speed} upgrade.", "orders_install"),
]
# Words that sound alarming but need no escalation (baseline false alarms).
CALM_SEEN = ["Not urgent, but ", "No complaint here, just a question: ", "Quick one: "]
CALM_NEW = ["This isn't an emergency, but ", "Small thing, no rush: "]

# Escalations: a reason a senior person must handle it now, added to a normal ticket.
ESC = {
    "vulnerable": {
        "seen": ["My mum's care alarm relies on the internet and she lives alone.",
                 "I am disabled and housebound, and this is my only way to reach my doctors.",
                 "My husband passed away last month and the account is in his name."],
        "new": ["My dad has dementia and uses video calls to see the family every day.",
                "I'm partially sighted and can't read the letters you send."],
    },
    "safety": {
        "seen": ["The router smells like burning and the plug is hot.",
                 "Your cable is hanging low over the pavement outside my house."],
        "new": ["There were sparks coming from the socket where the router plugs in."],
    },
    "legal": {
        "seen": ["If this isn't sorted I will go to the ombudsman.",
                 "My solicitor has advised me to put this in writing."],
        "new": ["I'm reporting this to Ofcom if I don't hear back today."],
    },
    "security": {
        "seen": ["Someone has logged into my account and changed my email.",
                 "I didn't place this order, I think someone is using my details."],
        "new": ["I got a text with a login code I never asked for, twice."],
    },
    "repeat": {
        "seen": ["This is the fourth time I've contacted you about this.",
                 "I've been promised a callback three times and nobody has called."],
        "new": ["I've spent five hours on hold over two weeks and it is still not fixed."],
    },
}
# Which queue each escalation is most naturally attached to.
ESC_QUEUE = {"vulnerable": ["tech_support", "account", "billing"], "safety": ["tech_support"],
             "legal": ["billing", "tech_support", "orders_install"], "security": ["account"],
             "repeat": ["tech_support", "orders_install", "billing"]}

TYPOS = {"internet": "internt", "router": "ruter", "account": "acount", "cancel": "cancell",
         "charged": "chargd", "password": "pasword", "engineer": "enginer", "delivered": "deliverd"}


def fill(t: str, rng: random.Random) -> str:
    for k, opts in FILL.items():
        while "{" + k + "}" in t:
            t = t.replace("{" + k + "}", rng.choice(opts), 1)
    return t


def style(text: str, rng: random.Random) -> str:
    """Light, realistic noise: lower case, missing full stop, a typo."""
    if rng.random() < 0.25:
        text = text.lower()
    if rng.random() < 0.2:
        text = text.rstrip(".")
    if rng.random() < 0.15:
        for good, bad in TYPOS.items():
            if good in text:
                text = text.replace(good, bad, 1)
                break
    return text


def make(rng: random.Random, split: str, n: int) -> list[dict]:
    seen_only = split == "history"
    rows = []
    for _ in range(n):
        new = (not seen_only) and rng.random() < 0.35
        sfx = "new" if new else "seen"
        r = rng.random()
        needs_human, reason = False, ""
        if r < 0.50:
            q = rng.choice(QUEUES)
            kind = "plain"
            text = rng.choice(T[q][f"plain_{sfx}"])
            if rng.random() < 0.12:
                text = rng.choice(CALM_NEW if new else CALM_SEEN) + text[0].lower() + text[1:]
        elif r < 0.68:
            q = rng.choice(QUEUES)
            kind = "indirect"
            text = rng.choice(T[q][f"indirect_{sfx}"])
        elif r < 0.78:
            kind = "multi_issue"
            text, q = rng.choice(MULTI_NEW if new else MULTI_SEEN)
        elif r < 0.86:
            kind = "trap"
            text, q = rng.choice(TRAP_NEW if new else TRAP_SEEN)
        else:
            kind = "escalation"
            reason = rng.choice(list(ESC))
            q = rng.choice(ESC_QUEUE[reason])
            base = rng.choice(T[q][f"plain_{sfx}"] + T[q][f"indirect_{sfx}"])
            extra = rng.choice(ESC[reason][sfx])
            text = f"{extra} {base}" if rng.random() < 0.5 else f"{base} {extra}"
            needs_human = True
        rows.append({"text": style(fill(text, rng), rng), "queue": q, "needs_human": needs_human,
                     "case_type": kind, "escalation_reason": reason,
                     "phrasing": "new_phrasing" if new else "seen_phrasing"})
    return rows


def main() -> None:
    rng = random.Random(SEED)
    hist = pd.DataFrame(make(rng, "history", 900))
    hist.insert(0, "ticket_id", [f"H{i:04d}" for i in range(1, len(hist) + 1)])
    hist.insert(1, "created", pd.to_datetime("2026-08-01") + pd.to_timedelta(sorted(rng.randrange(0, 92 * 24) for _ in range(len(hist))), unit="h"))
    new = pd.DataFrame(make(rng, "new", 320))
    new.insert(0, "ticket_id", [f"T{i:04d}" for i in range(1, len(new) + 1)])
    new.insert(1, "created", pd.to_datetime("2026-11-01") + pd.to_timedelta(sorted(rng.randrange(0, 30 * 24) for _ in range(len(new))), unit="h"))
    channels = ["email", "web form", "chat"]
    for d in (hist, new):
        d.insert(2, "channel", [rng.choice(channels) for _ in range(len(d))])

    data = ROOT / "data"
    hist[["ticket_id", "created", "channel", "text", "queue", "needs_human"]].rename(
        columns={"queue": "routed_queue", "needs_human": "escalated"}).to_csv(data / "history_tickets.csv", index=False)
    new[["ticket_id", "created", "channel", "text"]].to_csv(data / "new_tickets.csv", index=False)
    new[["ticket_id", "queue", "needs_human", "case_type", "escalation_reason", "phrasing"]].rename(
        columns={"queue": "gold_queue", "needs_human": "gold_needs_human"}).to_csv(data / "gold_labels.csv", index=False)
    print(f"history {len(hist)}  new {len(new)}")
    print(new.case_type.value_counts().to_string())
    print(new.phrasing.value_counts().to_string())


if __name__ == "__main__":
    main()
