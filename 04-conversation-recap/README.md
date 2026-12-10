# 04 · Conversation Recap Assistant

**Turn every customer call into a short, correct note the next agent can act on, without making anything up.**

> Harbour Home Insurance is a fictional insurer. The 30 call transcripts are synthetic, with 165 key facts planted in them (policy numbers, amounts, dates, promises) and 18 mid-call corrections. So every recap can be checked for what it got right, what it left out and what it made up. How to run it: [RUN.md](RUN.md).

---

## 1. Problem

After every call, a Harbour agent types a note into the customer record: why they called, the key numbers, what was agreed and what happens next. The next agent relies on that note instead of listening to the call. Two things go wrong:

- **Slow:** writing a good note takes about **2.5 minutes**. At 30,000 calls a month that is about **1,250 agent hours**.
- **Bad notes cause repeat calls:** a missing callback deadline or the wrong refund amount means the customer calls back, or gets a wrong answer.

An AI recap could save most of that time. But it brings a new risk: **hallucination**, a recap that states a detail nobody said. In insurance, a made-up amount or date in the customer record is worse than no note at all.

**Persona:** the PM for the contact centre's agent tools. Their goals are less after-call work, notes that are complete and correct, and no invented promises in the customer record.

**Question this project answers:** can AI write call recaps that are more complete than the simple alternative, and can we catch it automatically when it makes something up?

**How each recap is judged:**

| Check | What it means | Example |
|---|---|---|
| **Accuracy** | Each key fact is in the recap, with the *final* value | Goodwill payment £150 |
| **Missing details** | Key facts that were left out | No callback deadline |
| **Outdated values** | A value that was changed during the call | "£500" (asked for, refused) instead of "£150" (agreed) |
| **Hallucinations** | A detail that is not in the call at all | "Manager callback booked for 4 December" |

Six kinds of call, five of each: new water-leak claim, complaint about a repair delay, change of address, cancellation, missed payment, and adding a valuable item. 18 calls contain a correction, such as *"On Thursday. Actually no, sorry, it was Wednesday"* or *"I can't authorise £500, but I can offer £150"*.

## 2. Prototype

A small Python app in three steps:

1. **Recap:** Claude (Opus 5.5) reads the transcript and writes a note of at most 80 words in a fixed shape: **Issue / Details / Agreed / Follow-up**. The fixed shape means the next agent always knows where to look.
2. **Check:** an automatic **fact checker** pulls every checkable detail out of the recap (amounts, policy and claim numbers, postcodes, dates, weekdays, card endings, "5 working days") and looks for each one in the transcript. Anything not found is flagged before the note is saved.
3. **Show:** a Streamlit app with four tabs: *Recap a call* (pick a call or edit the transcript, see both recaps and the checker's verdict), *Baseline vs AI*, *Fact checker* (how well it catches planted errors) and *Call explorer*.

The prompt has four rules that matter for product quality:
- Only facts said in the call. Never guess a date, amount or name.
- If something changed during the call, give only the final value.
- Copy reference numbers, amounts and dates exactly.
- Leave out greetings, small talk and apologies.

Files: [`app/ai_recap.py`](app/ai_recap.py) (prompt), [`app/checker.py`](app/checker.py) (fact checker), [`app/evaluate.py`](app/evaluate.py) (scoring), [`app/app.py`](app/app.py) (the app).

## 3. Baseline

The bar to beat is an **extractive recap**, the "key moments" feature in many call-recording tools ([`app/baseline.py`](app/baseline.py)). It copies the most important lines of the transcript word for word (lines with rare words and numbers score highest) up to about 70 words, in their original order.

It is free, instant and **cannot hallucinate**: every word is copied from the call. That makes it a strong, fair baseline on exactly the risk that worries people most about AI.

Both methods are scored against the **answer key** ([`data/key_facts.csv`](data/key_facts.csv) and [`data/outdated.csv`](data/outdated.csv)): each key fact has a pattern that finds it in a recap, and each correction has a pattern for the old value.

## 4. Results

| | Extractive baseline | Claude |
|---|---|---|
| **Key facts included** | 84% | **100%** ⚠️ |
| Recaps with every key fact | 15 of 30 | **30 of 30** |
| Key facts missing | 26 | **0** |
| Recaps showing an old *and* a new value (reader must work out which is final) | 12 of 18 corrected calls | **0** |
| Recaps stating only an outdated value | 0 | 0 |
| Recaps with a made-up detail (found by the checker) | 0 | 0 |
| Average length | 69 words | **43 words** |
| Shape | Copied lines, including small talk | Issue / Details / Agreed / Follow-up |
| Cost per 1,000 calls (estimate) | $0 | ~$4.80 on Opus 5.5, ~$0.12 on Haiku 5.5 |

**The fact checker, tested on purpose.** Each of Claude's 30 recaps was broken in three ways and run through the checker ([`output/checker_test.csv`](output/checker_test.csv)):

| Kind of planted error | Caught |
|---|---|
| Changed amount (£150 → £175) | **20 of 20** |
| Invented date ("Manager callback booked for 4 December") | **30 of 30** |
| Invented statement with no number ("Customer asked for the call to be escalated to a manager") | **0 of 30** ⚠️ |

*Monthly estimate: 30,000 calls × 2.5 min to write a note by hand = about 1,250 agent hours. Checking an AI recap takes about 30 seconds, about 250 hours. That frees about 1,000 hours (≈ £22,000 a month at £22 an hour) for about $144 a month on Opus 5.5 or $4 on Haiku 5.5. These are assumptions to show scale, not measurements.*

**What the numbers mean for a PM**

- **The baseline misses the details that drive repeat calls.** It never captured the **excess** on a new claim or the **callback deadline** on a complaint, because those lines look ordinary next to lines full of numbers. It also missed the policy number in 28% of calls and spent words on lines like *"Agent: Harbour Home Insurance, Ellie speaking."*
- **Corrections are where copying breaks down.** In 12 of the 18 corrected calls, the baseline copied both values, e.g. *"About £4,000. Actually, the receipt says £4,500."* Nothing it wrote is false, but the next agent has to work out which number is final. Claude gave only the final value every time.
- **Claude is shorter *and* more complete.** 43 words vs 69, with every key fact, in a fixed shape the next agent can scan in seconds.
- **Hallucination is the real risk, and it can be half-checked automatically.** The fact checker caught every changed amount and invented date, with no false alarms on the real recaps. That covers the most dangerous errors: wrong money and wrong deadlines.
- **The checker's blind spot is made-up statements.** *"Customer asked for the call to be escalated"* contains no number or date, so the checker cannot see it. That is why a person still has to confirm each recap.

**Trade-offs**

| | Extractive baseline | Claude + fact checker |
|---|---|---|
| Cost | Free | About $4.80 per 1,000 calls (Opus), pennies on Haiku |
| Speed | Instant | A few seconds per call, ready before the agent finishes wrap-up |
| Can it invent things? | No | Yes, rarely; numbers and dates are checked automatically, statements are not |
| Readability | Raw transcript lines | Structured note |
| Handles corrections | Copies both values | Keeps the final value |

**⚠️ Honest limitation.** Claude's saved recaps were written in the same build session that wrote the synthetic calls. So 100% of key facts and 0 hallucinations are an **upper bound**, not a real-world number. Real calls are longer, messier, and come from speech-to-text with errors, which this test does not include. For an independent score, run `python app/ai_recap.py` with an API key. The fact checker's results (caught every changed number and invented date, missed every invented statement) do not depend on who wrote the recaps, so they should hold.

The real test is **200 real call recordings, with notes checked by team leaders**, scored the same way.

## 5. Product decision

**Decision: ship AI recaps as a draft the agent confirms, never as a note saved automatically. Every recap goes through the fact checker first, and anything it flags is highlighted for the agent to fix.**

**Why:** the AI note is shorter and more complete than copied lines, and it handles mid-call corrections, the main weakness of the baseline. It saves about 2 minutes per call, roughly 1,000 agent hours a month, for a few dollars. The checker catches the most harmful hallucinations (wrong amounts and dates). The remaining risk, an invented statement, is handled by the agent's 30-second confirmation.

**Launch plan and guardrails**

1. **Before launch:** run Claude on 200 real calls (with speech-to-text). Team leaders score each recap for missing facts and made-up details. Go ahead only if **at least 95% of key facts** are present and **under 1% of recaps** contain a made-up detail.
2. **Draft, not autopilot:** the recap appears in the wrap-up screen. The agent reads it, edits it if needed and clicks *Save*. Highlighted details (flagged by the checker) must be fixed or confirmed before saving.
3. **Measure edits:** log how much agents change each recap. Many edits on one kind of call show where the prompt needs work.
4. **Model choice:** start on Opus 5.5. Run Haiku 5.5 on the same 200 calls and switch if it is within 2 points on facts and has no more hallucinations, since it is about 40× cheaper.
5. **Every month:** a team leader audits 50 random saved notes against the recording.
6. **Next experiment:** extend the checker to statements, by asking a second, cheap model call *"Is each sentence of this recap supported by the transcript?"*, and measure whether it catches the planted statements without many false alarms.

**Success metrics:** after-call work time down from about 2.5 min to under 1 min; repeat calls caused by "no record of what was agreed" down; zero audited notes with a made-up amount or date.

**What would change the decision:** a hallucination rate above 1% on real calls, agents saving recaps without reading them (very short time on the wrap-up screen), or speech-to-text errors creating wrong numbers that the checker can't catch because they are "in the transcript".
