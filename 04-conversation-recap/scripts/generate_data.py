"""
Generate customer service call transcripts for Harbour Home Insurance, a FICTIONAL insurer.

Why synthetic: every call has planted key facts (the "answer key"), so a recap can be
checked automatically for what it got right, what it missed and what it made up.

Six kinds of call, five of each (30 calls). About half contain a CORRECTION: a detail
that is said, then changed ("the 3rd... sorry, the 2nd"), or an offer that is turned
down and replaced. A good recap keeps the final value only.

Run:  python scripts/generate_data.py
Out:  data/calls.csv         one row per call: call_id, call_type, agent, transcript
      data/key_facts.csv     answer key: the facts a recap must contain, with a pattern that finds each one
      data/outdated.csv      values that were said and then changed; a recap that states them is wrong
"""
from __future__ import annotations

import random
from pathlib import Path

import pandas as pd

SEED = 21
ROOT = Path(__file__).resolve().parents[1]

AGENTS = ["Priya", "Tom", "Grace", "Marcus", "Ellie", "Sam"]
CUSTOMERS = ["Mrs Okafor", "Mr Bennett", "Ms Lindqvist", "Mr Haddad", "Mrs Clarke", "Mr Novak",
             "Ms Ferreira", "Mr Doyle", "Mrs Patel", "Mr Kowalski"]
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
SMALL_TALK = [
    ["Customer: Sorry, the dog is barking, give me a second.", "Agent: No problem at all, take your time."],
    ["Customer: It's been one of those weeks, honestly.", "Agent: I completely understand. Let's get this sorted for you."],
    ["Customer: Is this call being recorded?", "Agent: Yes, calls are recorded for training and quality purposes."],
]


def pol(rng):
    return f"HH-{rng.randint(100000, 999999)}"


def money(rng, lo, hi, step=5):
    return rng.randrange(lo, hi, step)


def date(rng):
    return f"{rng.randint(2, 27)} {rng.choice(['November', 'December'])}"


def claim_new(rng, fix):
    p, ref, excess = pol(rng), f"CLM-{rng.randint(10000, 99999)}", rng.choice([100, 250, 350])
    d_said, d_final = rng.sample(DAYS, 2)
    visit, slot = date(rng), rng.choice(["morning", "afternoon"])
    photos = rng.choice(DAYS)
    lines = [
        "Agent: Harbour Home Insurance, {agent} speaking, how can I help?",
        "Customer: Hi, I need to make a claim. We've had water coming through the kitchen ceiling.",
        "Agent: I'm sorry to hear that. Can I take your policy number?",
        f"Customer: Yes, it's {p}.",
        "Agent: Thank you, {cust}. When did you first notice the leak?",
        (f"Customer: On {d_said}. Actually no, sorry, it was {d_final}, I was working from home that day."
         if fix else f"Customer: On {d_final}, I was working from home that day."),
        "Agent: And has the water been stopped?",
        "Customer: Yes, a plumber came out and fixed a pipe under the bath upstairs.",
        "Agent: Good. Please keep the plumber's invoice, we'll need it.",
        f"Agent: I've opened a claim for you. Your claim reference is {ref}.",
        f"Agent: Just so you know, the excess on your policy is £{excess}.",
        "Customer: Okay, that's fine.",
        f"Agent: I've booked a loss adjuster to visit on {visit}, in the {slot}.",
        f"Agent: Could you email photos of the ceiling and the damaged cupboards by {photos}?",
        "Customer: I can do that.",
        "Agent: Is there anything else I can help with today?",
        "Customer: No, that's everything, thanks.",
    ]
    facts = [("policy number", p.replace("-", r"[- ]?")), ("claim reference", ref.replace("-", r"[- ]?")),
             ("leak noticed on", d_final), ("excess", rf"£\s?{excess}\b"),
             ("loss adjuster visit", visit.split()[0] + r"(st|nd|rd|th)?\s+" + visit.split()[1]),
             ("customer sends photos", rf"photo.*{photos}|{photos}.*photo")]
    outdated = [("leak noticed on", rf"\bOn {d_said}\b|noticed\W+(?:on\W+)?{d_said}")] if fix else []
    return lines, facts, outdated


def claim_delay(rng, fix):
    ref = f"CLM-{rng.randint(10000, 99999)}"
    weeks = rng.choice([5, 6, 7, 8])
    asked, agreed = rng.choice([300, 400, 500]), rng.choice([100, 150, 200])
    cb = rng.choice(["48 hours", "2 working days", "Friday"])
    lines = [
        "Agent: Harbour Home Insurance, {agent} speaking.",
        f"Customer: Hi, I'm calling about claim {ref}. The repairs still haven't started.",
        "Agent: I'm sorry, {cust}. Let me take a look.",
        f"Customer: It's been {weeks} weeks since the adjuster came. We can't use the bathroom properly.",
        "Agent: I can see the contractor, Bayside Repairs, has not booked a start date yet.",
        "Customer: This is the third time I've called. Nobody calls me back.",
        "Agent: That's not acceptable, and I apologise.",
    ]
    if fix:
        lines += [f"Customer: I think I deserve £{asked} for all this.",
                  f"Agent: I can't authorise £{asked}, but I can offer £{agreed} as a goodwill payment today.",
                  "Customer: Fine, I'll take that."]
    else:
        lines += [f"Agent: I'd like to offer £{agreed} as a goodwill payment for the delay.",
                  "Customer: Thank you, that helps."]
    lines += [
        "Agent: I'm also raising a formal complaint and escalating the repair to our supplier manager.",
        f"Agent: The supplier manager will call you within {cb}." if cb != "Friday"
        else "Agent: The supplier manager will call you by Friday.",
        "Customer: Okay. Please make sure they actually do.",
    ]
    facts = [("claim reference", ref.replace("-", r"[- ]?")), ("goodwill payment", rf"£\s?{agreed}\b"),
             ("complaint raised", r"complaint"), ("callback deadline", cb.replace(" ", r"\s?")),
             ("weeks of delay", rf"\b{weeks}\s?(weeks|wks)")]
    outdated = [("goodwill payment", rf"£\s?{asked}\b")] if fix else []
    return lines, facts, outdated


def address_change(rng, fix):
    p = pol(rng)
    pc_old, pc_new = f"BS{rng.randint(1, 16)} {rng.randint(1, 9)}QT", f"BS{rng.randint(1, 16)} {rng.randint(1, 9)}LR"
    move = date(rng)
    up = rng.choice([4.20, 6.75, 8.10, 3.50])
    lines = [
        "Agent: Harbour Home Insurance, {agent} speaking.",
        "Customer: Hi, we're moving house and I need to update my policy.",
        "Agent: Congratulations! Can I have your policy number?",
        f"Customer: {p}.",
        "Agent: Thank you. What's the new address?",
        (f"Customer: 14 Linden Road, postcode {pc_old}. Oh wait, that's the old one. The new postcode is {pc_new}."
         if fix else f"Customer: 14 Linden Road, postcode {pc_new}."),
        "Agent: And when do you move in?",
        f"Customer: We get the keys on {move}.",
        "Agent: I'll set the change to start that day.",
        "Customer: Will the price change?",
        f"Agent: Yes, the new area costs a bit more, so your premium goes up by £{up:.2f} a month.",
        "Customer: That's okay.",
        "Agent: Your updated documents will be emailed within 2 working days.",
        "Customer: Perfect, thank you.",
    ]
    facts = [("policy number", p.replace("-", r"[- ]?")), ("new postcode", pc_new.replace(" ", r"\s?")),
             ("move date", move.split()[0] + r"(st|nd|rd|th)?\s+" + move.split()[1]),
             ("premium change", rf"£\s?{up:.2f}"), ("documents emailed", r"2 working days|two working days")]
    outdated = [("new postcode", pc_old.replace(" ", r"\s?"))] if fix else []
    return lines, facts, outdated


def cancellation(rng, fix):
    p = pol(rng)
    refund, fee = money(rng, 60, 220), rng.choice([25, 30, 35])
    card = rng.randint(1000, 9999)
    end = rng.choice(["30 November", "31 December"])
    lines = [
        "Agent: Harbour Home Insurance, {agent} speaking.",
        "Customer: I'd like to cancel my home insurance, please. I've found a cheaper quote.",
        "Agent: I'm sorry to hear that. What's your policy number?",
        f"Customer: {p}.",
        "Agent: Is there anything we could do to keep you?",
        "Customer: Not really, the other quote is a lot cheaper.",
    ]
    if fix:
        lines += ["Customer: Can you cancel it from today?",
                  f"Agent: I can. Though your new cover doesn't start until {end}, so you'd have a gap.",
                  f"Customer: Oh, good point. Make it {end} then."]
    else:
        lines += [f"Customer: The new policy starts on {end}, so cancel it from then."]
    lines += [
        f"Agent: Done. Cover ends on {end}.",
        f"Agent: You'll get a refund of £{refund} for the unused months, minus a £{fee} cancellation fee.",
        f"Agent: It goes back to the card ending {card} within 5 working days.",
        "Customer: Great, thanks.",
    ]
    facts = [("policy number", p.replace("-", r"[- ]?")), ("cover end date", end.replace(" ", r"(st|th)?\s+")),
             ("refund amount", rf"£\s?{refund}\b"), ("cancellation fee", rf"£\s?{fee}\b"),
             ("refund to card", rf"{card}"), ("refund timing", r"5 working days|five working days")]
    outdated = [("cover end date", r"\b(from )?today\b")] if fix else []
    return lines, facts, outdated


def missed_payment(rng, fix):
    p = pol(rng)
    amt = rng.choice([32.40, 41.15, 27.90, 55.60])
    d_old, d_new = rng.sample(["5", "8", "12", "15", "19"], 2)
    stop = date(rng)
    lines = [
        "Agent: Harbour Home Insurance, {agent} speaking.",
        "Customer: Hi, I got a letter saying my payment failed.",
        "Agent: Let me check. Can I have your policy number?",
        f"Customer: {p}.",
        f"Agent: Yes, this month's direct debit of £{amt:.2f} was returned by your bank.",
        "Customer: I changed banks last month, that's probably why.",
        "Agent: That would explain it. I've updated the bank details you just gave me.",
        (f"Agent: Shall I take the payment again on the {d_old}th?" if fix else ""),
        (f"Customer: Can we do the {d_new}th instead? That's after payday." if fix else ""),
        f"Agent: Sure, we'll retry the £{amt:.2f} on the {d_new}th of this month.",
        "Agent: Your policy stays active in the meantime.",
        f"Agent: If that payment also fails, cover will stop on {stop}.",
        "Customer: Understood, it won't fail this time.",
    ]
    lines = [l for l in lines if l]
    facts = [("policy number", p.replace("-", r"[- ]?")), ("amount", rf"£\s?{amt:.2f}"),
             ("retry date", rf"\b{d_new}th\b"), ("policy still active", r"active|still covered|cover continues|remains in force"),
             ("cover stops if fails", stop.split()[0] + r"(st|nd|rd|th)?\s+" + stop.split()[1])]
    outdated = [("retry date", rf"\b{d_old}th\b")] if fix else []
    return lines, facts, outdated


def add_item(rng, fix):
    p = pol(rng)
    item = rng.choice(["engagement ring", "road bike", "camera kit", "watch"])
    v_said, v_final = rng.choice([(4000, 4500), (2800, 3200), (6000, 6500)])
    if not fix:
        v_said = v_final
    prem = rng.choice([38, 46, 52, 61])
    by = date(rng)
    lines = [
        "Agent: Harbour Home Insurance, {agent} speaking.",
        f"Customer: Hi, I'd like to add {'an' if item[0] in 'aeiou' else 'a'} {item} to my policy so it's covered away from home.",
        "Agent: Of course. Policy number, please?",
        f"Customer: {p}.",
        f"Agent: And what's the {item} worth?",
        (f"Customer: About £{v_said:,}. Actually, the receipt says £{v_final:,}." if fix
         else f"Customer: £{v_final:,}, I have the receipt."),
        f"Agent: For £{v_final:,} we need a receipt or valuation certificate. Can you send it by {by}?",
        "Customer: Yes, I'll scan it in.",
        f"Agent: Adding it costs £{prem} a year, and cover starts today.",
        "Customer: Great.",
    ]
    facts = [("policy number", p.replace("-", r"[- ]?")), ("item", item.split()[-1]),
             ("value", rf"£\s?{v_final:,}".replace(",", ",?")), ("premium increase", rf"£\s?{prem}\b"),
             ("receipt deadline", by.split()[0] + r"(st|nd|rd|th)?\s+" + by.split()[1]),
             ("cover starts", r"today|immediately|straight away")]
    outdated = [("value", rf"£\s?{v_said:,}".replace(",", ",?"))] if fix else []
    return lines, facts, outdated


KINDS = {"new_claim": claim_new, "repair_delay_complaint": claim_delay, "change_of_address": address_change,
         "cancellation": cancellation, "missed_payment": missed_payment, "add_valuable": add_item}


def main() -> None:
    rng = random.Random(SEED)
    calls, facts, outdated = [], [], []
    i = 0
    for kind, fn in KINDS.items():
        for k in range(5):
            i += 1
            cid = f"C{i:02d}"
            fix = k % 2 == 0  # 3 of 5 calls of each kind contain a correction
            lines, f, o = fn(rng, fix)
            agent, cust = rng.choice(AGENTS), rng.choice(CUSTOMERS)
            lines = [l.format(agent=agent, cust=cust) for l in lines]
            # A little small talk in the middle, as real calls have.
            pos = rng.choice([j for j in range(3, len(lines) - 2) if lines[j - 1].startswith("Customer")]
                             or [3])
            lines[pos:pos] = rng.choice(SMALL_TALK)
            calls.append({"call_id": cid, "call_type": kind, "agent": agent, "customer": cust,
                          "has_correction": fix, "transcript": "\n".join(lines)})
            facts += [{"call_id": cid, "fact": n, "pattern": pat} for n, pat in f]
            outdated += [{"call_id": cid, "fact": n, "outdated_pattern": pat} for n, pat in o]
    data = ROOT / "data"
    pd.DataFrame(calls).to_csv(data / "calls.csv", index=False)
    pd.DataFrame(facts).to_csv(data / "key_facts.csv", index=False)
    pd.DataFrame(outdated).to_csv(data / "outdated.csv", index=False)
    print(len(calls), "calls,", len(facts), "key facts,", len(outdated), "corrections")


if __name__ == "__main__":
    main()
