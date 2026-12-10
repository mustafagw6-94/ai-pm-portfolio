# 03 · Support Ticket Routing

**Send every support ticket to the right team first time, and spot the ones where a senior person must step in now.**

> Kitewire is a fictional home broadband provider. Its 900 past tickets (Aug to Oct 2026) and 320 new tickets (Nov 2026) are synthetic. Every new ticket has a planted correct team and a planted "needs a human now" flag, so every routing decision can be checked. How to run it: [RUN.md](RUN.md).

---

## 1. Problem

Kitewire gets about 12,000 support tickets a month by email, web form and chat. Five teams handle them: Billing, Tech support, Account, Cancellations, and Orders & installs. Today, keyword rules in the help desk tool decide where each ticket goes. Two things go wrong:

- **Wrong team:** a ticket that says *"I don't want to cancel, I just need to update my payment details"* goes to Cancellations because it contains "cancel". That team has to notice, pass it on, and the customer waits hours longer.
- **Missed emergencies:** some tickets need a senior person **now**: a customer whose mum's care alarm depends on the internet, a router that smells of burning, someone whose account was taken over. Keyword alarms catch the loud ones ("ombudsman") and miss the quiet ones.

**Persona:** the PM for support operations. Their goals are faster first response, less agent time spent sorting and passing tickets on, and no vulnerable customer left in a normal queue.

**Question this project answers:** can an AI router send more tickets to the right team than keyword rules, without creating new risks, and can it tell when a human must step in?

**What a good router should handle.** The 320 new tickets are a mix of five kinds:

| Kind | Example | Count |
|---|---|---|
| Plain: one issue, obvious words | "Wifi is really slow, only 8 Mbps on a speed test." | 170 |
| Indirect: no obvious words | "The little box in the hall is blinking orange." | 52 |
| Escalation: a senior person must act now | "My mum's care alarm relies on the internet and she lives alone. Internet has been down since this morning." | 47 |
| Multi-issue: two topics, one team must act first | "The engineer never came and now I've been billed for the installation." | 28 |
| Trap: a word pointing the wrong way | "My bill shows a charge for the router delivery but the router never arrived." | 23 |

About a third of the new tickets (119) use **wording that never appears in the past tickets**. That tests whether the AI understands the request or only remembers old tickets.

## 2. Prototype

A small Python app in three steps:

1. **Learn from history:** every past ticket is turned into an *embedding*, a list of 256 numbers that captures what it means. The model is **WordLlama** (16 MB), the same one as project 02. It runs on a laptop with **no API key, no internet and no running cost**. Two small classifiers learn from the 900 past tickets the team already sorted: one picks the **team** (with a confidence from 0 to 100%), the other gives an **escalation score** (how likely it is that a senior person must step in).
2. **Decide what to do:** a simple policy turns the numbers into an action.
   - Escalation score 30% or more: **flag for a senior person now**.
   - Team confidence 50% or more: **send straight to that team**.
   - Below 50%: **send to triage**, where a person sorts it. The AI does not guess when it is unsure.
3. **Show:** a Streamlit app with five tabs: *Try a ticket* (type any message and see both methods), *Rules vs AI*, *Automation dial* (move the confidence cut-off and watch the trade-off), *Needs a human?* (every escalation, caught and missed) and *Ticket explorer*.

Design choices that matter for product quality:
- **"I'm not sure" is an allowed answer.** Sending a ticket to triage costs about 1.5 minutes of a person's time. Sending it to the wrong team costs about 5 minutes and 6 hours of the customer's waiting time. So a low-confidence ticket should go to a person, not to the AI's best guess.
- **Two separate questions.** *Which team?* and *Does a human need to step in now?* are scored separately, because a billing question can also be an emergency.
- **Learns from decisions the team already made.** No new labelling is needed to start: the help desk already records which team closed each ticket.

Files: [`app/router.py`](app/router.py) (the AI router and policy), [`app/baseline.py`](app/baseline.py) (the rules), [`app/evaluate.py`](app/evaluate.py) (scoring), [`app/app.py`](app/app.py) (the app).

## 3. Baseline

The bar to beat is **what most help desks do today: keyword rules** (like Zendesk "triggers"), checked in order, first match wins ([`app/baseline.py`](app/baseline.py)). For example, "cancel", "leave" or "switching" goes to Cancellations; "bill", "charge" or "refund" goes to Billing. A ticket with no matching word goes to triage. For escalations, any of 14 alarm words ("ombudsman", "solicitor", "urgent", "burning", "hacked", "disabled"…) flags the ticket.

It is free, instant and easy to explain. It is a fair baseline, not a straw man: the rules were written to fit Kitewire's tickets.

Both methods are scored against the **answer key** ([`data/gold_labels.csv`](data/gold_labels.csv)): the correct team and whether a senior person was needed.

## 4. Results

| | Keyword rules | AI router |
|---|---|---|
| **Right team first time** | 60% | **89%** |
| Sent to the wrong team | 20% | **3%** |
| Sorted by hand (triage) | 20% | **8%** |
| Right team: plain tickets | 82% | **92%** |
| Right team: indirect tickets | 23% | **81%** |
| Right team: multi-issue tickets | 29% | **93%** |
| Right team: trap tickets | 26% | **91%** |
| AI's top guess right: wording it had seen before | 63% | 100% ⚠️ |
| **AI's top guess right: wording it had never seen** | 54% | **79%** |
| Escalations caught (of 47) | 22 | **34** |
| False alarms | 13 | **2** |
| Agent hours a month on sorting and re-routing (estimate) | 261 | **52** |
| Cost of that time a month (estimate) | £5,741 | **£1,155** |
| Running cost | Free | Free (local model, under 1 ms a ticket) |

*Monthly estimate: 12,000 tickets × (share sent to triage × 1.5 min + share sent to the wrong team × 5 min) at £22 an hour. These are assumptions to show scale, not measurements.*

**What the numbers mean for a PM**

- **The big win is fewer wrong teams.** The rules send 1 ticket in 5 to the wrong team. That is about **2,400 tickets a month** bouncing between teams, each one adding hours to the customer's wait. The AI cuts that to about 340.
- **The rules break exactly where customers talk normally.** On plain tickets the rules do fine (82%). On tickets without the obvious words (*"Nobody came on Friday even though I took the day off work"*), with two topics, or with a misleading word, the rules fall to about 25%. The AI stays around 80 to 93%.
- **Saying "not sure" is a feature.** The AI sent 26 tickets to triage instead of guessing. The *Automation dial* tab shows the trade-off: a lower cut-off routes everything but sends 8% to the wrong team; at 50%, only 3% go to the wrong team and 8% are sorted by hand.
- **The realistic number is 79%, not 89%.** On wording it had seen before, the AI was always right, which mostly shows it remembers. On new wording its top guess was right 79% of the time, still far ahead of the rules (54%). Real customers will write in ways the history doesn't cover, so plan around the lower number. Example miss: *"I need to put the contract into my name now my flatmate has left"* went to Cancellations instead of Account.
- **Escalations: better, but not good enough to trust alone.** The AI caught 34 of 47 with only 2 false alarms. The rules caught 22 with 13 false alarms (*"Not urgent, but when will my new router be delivered?"*). But each method misses different things:
  - The **rules** catch every legal threat (15 of 15: "ombudsman" is a reliable word) but almost no vulnerable customers (3 of 13) or account take-overs (0 of 9).
  - The **AI** catches vulnerable customers (11 of 13) and safety risks (8 of 8) but only 8 of 15 legal threats.
  - **Together** they catch **41 of 47**. The 6 still missed are new wording the AI had never seen, e.g. *"I got a text with a login code I never asked for, twice"* (a likely account take-over).

**Trade-offs**

| | Keyword rules | AI router |
|---|---|---|
| Cost | Free | Free (local model); retraining takes seconds |
| Speed | Instant | Instant (under 1 ms a ticket) |
| Explainability | "It contained the word 'refund'" | A confidence score; harder to explain a single mistake |
| Upkeep | Someone edits keyword lists by hand | Retrain monthly on the latest sorted tickets |
| Failure mode | Wrong team, confidently | Unfamiliar wording: either triage (safe) or wrong team (rare) |

**⚠️ Honest limitations.**
- The past tickets and new tickets were written by the same author in the same session, from overlapping sentence templates. Two thirds of the new tickets repeat wording from the history, so the overall 89% is a **best case**. The 79% on new wording is closer to what to expect.
- The cut-offs (50% and 30%) were chosen while looking at these same 320 tickets, which makes the results **optimistic**.
- There are only 47 escalations, so the escalation numbers have wide error bars. Missing one vulnerable customer matters more than a percentage can show.

The real test is **1,000 real tickets from last month, with the team that finally closed each one as the answer**, plus a review of every ticket that was escalated. Expect the gap to shrink, but the direction to hold.

## 5. Product decision

**Decision: ship AI routing for team assignment, with a 50% confidence cut-off so unsure tickets go to a person. For escalations, don't let the AI work alone: flag a ticket if the AI *or* the alarm words fire, and keep a person reviewing the queue.**

**Why:** the AI sends the right team the ticket first time in 89% of cases vs 60%, and cuts wrong-team tickets from 20% to 3%. That saves about 200 agent hours a month and many hours of customer waiting, for no running cost. Escalation is the one area where a miss can hurt someone, and neither method is safe alone. Combined, they catch 41 of 47. The remaining gap is handled by people and process, not by trusting the model.

**Launch plan and guardrails**

1. **Before launch:** run both methods on 1,000 real tickets from last month. Go ahead only if the AI routes **at least 80%** to the right team and sends **under 5%** to the wrong team.
2. **Shadow mode for 2 weeks:** the AI suggests a team on each ticket, but the rules still decide. Agents mark when the AI's suggestion was wrong. This gives a real-world score at no risk.
3. **Then switch on in stages:** 25% of tickets, then 100%, if wrong-team transfers fall and first response time does not get worse.
4. **Escalation is a safety net, not a filter:** the AI can *add* tickets to the senior queue, but never *remove* one the alarm words flagged. A senior agent reviews the escalation queue every hour. Every escalation found later by an agent (not flagged at the start) is logged and used to retrain.
5. **Every month:** retrain on the latest sorted tickets, and re-check accuracy on 100 random tickets. If right-team drops below 80%, roll back to the rules while it is fixed.
6. **Next experiment:** send only the triage tickets (the 8% the AI is unsure about) to Claude, which can read the whole message and explain its choice. That costs pennies a month at this volume and could shrink the hand-sorting pile further.

**Success metrics:** wrong-team transfers down **75%**; time to first response down; tickets sorted by hand down by half; **zero** vulnerable-customer or safety tickets found late in a normal queue.

**What would change the decision:** real-world right-team accuracy under 80%, agents losing trust and re-routing by hand, or any serious escalation missed because the AI was relied on. If the escalation miss rate stays high, keep escalation fully with people and use the AI for routing only.
