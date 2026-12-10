# 07 · Spam Review Queue

**Keep fake and spam reviews off the site, with the moderators you actually have.**

> Forkcast is a fictional restaurant review site. Its 4,000 past reviews (already checked by moderators) and one day of 3,000 new reviews are synthetic. Every review has a planted label (genuine, or which kind of spam), so every decision can be checked. How to run it: [RUN.md](RUN.md).

---

## 1. Problem

Forkcast gets about 3,000 reviews a day. About 15% are spam: adverts, fake 5-star reviews bought by restaurants, fake 1-star attacks from competitors, and gibberish. The moderation team can check about **150 reviews a day** (5% of traffic). So the real question is not "can we detect spam?" but **"which 150 reviews should the moderators look at, and what can safely be decided without them?"**

Two failures matter, and they pull in opposite directions:

- **Spam published:** diners trust fake reviews, honest restaurants lose out, and the site loses credibility.
- **Genuine reviews removed:** a real customer's review disappears with nobody checking. That is unfair to the reviewer, and it looks like censorship if it was a negative review.

**Persona:** the PM for trust and safety. Their goal is to stop as much spam as possible without removing genuine reviews, within a fixed moderation budget.

**Question this project answers:** how much spam gets through with rules vs an AI model at today's moderator capacity, and how many moderators would each need to stop 95% of spam?

**What a good system should handle:**

| Kind | Example | Today |
|---|---|---|
| Promo | "Get 40% off your next meal with code EAT50 at cheap-eats-deals.biz" | 128 |
| Paid praise | "Perfect food, perfect service, perfect place. Five stars!!!" (new account, posted in a burst) | 173 |
| Competitor attack | "Got food poisoning here. Avoid at all costs. Ember Grill is far better." | 88 |
| Gibberish | "best restaurant food cheap food restaurant near me food deals" | 62 |
| Genuine, looks a bit like spam | "First review on here! Had to say the ramen was amazing", "Used the 2-for-1 offer from their newsletter" | 936 |
| Genuine | "Waited 20 minutes for a table even though we had booked." | 1,613 |

About a third of today's reviews (and 153 of the 451 spam reviews) use **wording that never appears in the past reviews**, to test whether the AI copes with spam it hasn't seen.

## 2. Prototype

A small Python app in three steps:

1. **Score:** each review's text is turned into an *embedding* (256 numbers that capture its meaning) by **WordLlama**, the same 16 MB local model as projects 02 and 03. Account signals are added: account age, number of reviews, posted in a burst, star rating. A small classifier, trained on the 4,000 reviews moderators already checked, gives a **spam probability** from 0 to 100%.
2. **Queue:** a policy turns the scores into three actions, within the moderators' capacity:
   - **Remove automatically** only when the AI is at least **98%** sure.
   - **Send to a moderator**: the riskiest of the rest, until the day's 150 slots are full.
   - **Publish** everything else.
3. **Show:** a Streamlit app with five tabs: *Capacity trade-off* (slide the moderator capacity and watch how much spam gets through), *Rules vs AI*, *Auto-remove dial*, *Try a review* and *Mistakes*.

Design choices that matter for product quality:
- **Capacity is a fixed input, not an afterthought.** Both methods are compared at the same number of moderated reviews, because that is the real limit.
- **Automatic removal has a very high bar.** Removing a genuine review with no human check is the worst outcome, so the AI only acts alone when it is almost certain. Everything uncertain goes to a person.
- **Text and account signals together.** A gushing 5-star review is suspicious from a 2-day-old account posting in a burst, and normal from a 3-year-old account.

Files: [`app/model.py`](app/model.py) (AI model), [`app/queue_policy.py`](app/queue_policy.py) (the queue), [`app/baseline.py`](app/baseline.py) (rules), [`app/evaluate.py`](app/evaluate.py) (scoring), [`app/app.py`](app/app.py) (the app).

## 3. Baseline

The bar to beat is **spam rules**, the way most review sites start ([`app/baseline.py`](app/baseline.py)). Eight rules each add 1 to a risk score: a link, a phone number, a discount code, shouting ("!!!" or CAPITALS), a word repeated 3+ times, a brand-new account with one review, posted in a burst, or naming a rival restaurant. Reviews with a link, phone number or code are **removed automatically** (adverts are never allowed). The rest are ranked by score for the moderators.

It is free, instant and easy to explain ("removed because it contained a link"). It is a fair baseline: the rules were written for Forkcast's spam.

Both are scored against the **answer key** ([`data/gold_labels.csv`](data/gold_labels.csv)). Moderators are assumed to make the right call on every review they check.

## 4. Results

At today's capacity of **150 moderated reviews a day**:

| | Spam rules | AI model | AI + advert rules |
|---|---|---|---|
| **Spam stopped** (of 451) | 50% | 96% | **97%** |
| **Spam published** | 227 | 19 | **14** |
| Removed automatically (all spam) | 103 | 338 | 356 |
| Caught by moderators | 121 | 94 | 81 |
| **Genuine reviews removed without a human** | **0** | **0** | **0** |
| Genuine reviews checked and approved by moderators | 29 | 56 | 69 |
| Spam published: wording seen before (of 298) | 124 | 3 | 1 |
| **Spam published: wording never seen (of 153)** | 103 | **16** | **13** |
| **Moderator capacity needed to stop 95% of spam** | 560 a day (7.0 h) | 150 a day (1.9 h) | **120 a day (1.5 h)** |
| Running cost | Free | Free (local model, under 1 ms a review) | Free |

**The capacity trade-off** ([`output/capacity_tradeoff.csv`](output/capacity_tradeoff.csv)): spam published per day as moderator capacity changes.

| Reviews moderated a day | 0 | 50 | 100 | **150** | 300 | 600 |
|---|---|---|---|---|---|---|
| Spam rules | 348 | 298 | 248 | **227** | 166 | 19 |
| AI model | 113 | 65 | 34 | **19** | 0 | 0 |

**The auto-remove dial** ([`output/auto_remove_dial.csv`](output/auto_remove_dial.csv)): what the AI removes with no human, by confidence.

| Remove automatically at | 50% | 80% | 90% | 95% | **98%** |
|---|---|---|---|---|---|
| Spam removed | 444 | 422 | 408 | 386 | **338** |
| Genuine reviews removed | 130 | 38 | 10 | 2 | **0** |

*Moderator time at 45 seconds a review. These are assumptions to show scale, not measurements.*

**What the numbers mean for a PM**

- **With the same team, the rules let half the spam through.** At 150 reviews a day, the rules publish 227 spam reviews. The moderators are busy, and 81% of what they see *is* spam, but the rules can't put the right reviews in front of them. Paid praise and competitor attacks have no links or codes, so they slip through.
- **The AI changes the staffing maths.** To stop 95% of spam, the rules need about **4 times the moderator capacity** (560 reviews a day vs 150). The AI does it with today's team, mainly by safely removing the obvious spam so moderators only see the hard cases.
- **The auto-remove line is the most important setting.** At 98%, the AI removed 338 spam reviews and **zero** genuine ones. Move it to 90% and 10 genuine reviewers lose their review with nobody checking. Most of them are enthusiastic first-time reviewers (*"First review on here! Had to say the ramen was amazing"*), who look exactly like paid praise. Those should go to a person, which is what the 98% line does.
- **Keep the advert rules.** The AI let through *"Message me on WhatsApp 020 7946 0018 for exclusive restaurant discounts"*, a new kind of advert it hadn't seen. The old rule "a phone number is never allowed" catches it for free. AI + advert rules is the best of the three.
- **New spam wording is where it weakens.** On wording seen before, the AI missed 3 of 298. On new wording, 16 of 153 (90% stopped vs 33% for the rules). Spammers change their wording constantly, so plan around the lower number and retrain often.
- **Moderators spend more time approving genuine reviews.** With AI + advert rules, 69 of the 150 reviews in the queue (46%) are genuine and just need approval, vs 19% with the rules. That's the system working as intended: the uncertain cases go to people. But it means moderator tools should make "approve" a one-click action.

**Trade-offs**

| | Spam rules | AI + advert rules |
|---|---|---|
| Cost | Free | Free (local model); retrain in seconds |
| Explainability | "Removed: contains a link" | A spam probability; harder to explain one removal |
| New spam tactics | Missed until someone writes a new rule | Partly caught; improves with each retrain |
| Moderator load | Needs about 4× today's team for 95% | Today's team is enough for 95% |
| Worst failure | Spam published | A genuine review removed (kept at 0 by the 98% line) |

**⚠️ Honest limitations.**
- The past and new reviews were written by the same author from overlapping templates. On wording seen before, the AI is almost perfect, which mostly shows it remembers. The new-wording numbers (90% stopped) are closer to real life, and real spammers adapt to whatever is blocking them.
- The 98% line and the capacity of 150 were chosen while looking at this same day of reviews, which makes the results **optimistic**.
- Moderators are assumed to always be right. Real moderators make mistakes, especially when tired or rushed.
- Real spam detection also uses signals not simulated here: IP addresses, device fingerprints and links between accounts.

The real test is **2 weeks of real reviews**, with every AI decision checked by moderators in shadow mode.

## 5. Product decision

**Decision: ship the AI model with the advert rules kept as a backstop. The AI only removes reviews on its own above 98% confidence; everything uncertain goes to moderators, riskiest first. Start in shadow mode.**

**Why:** with today's moderation team, the rules let half of the spam through. The AI + advert rules stop 97% of spam with the same team, and no genuine review was removed without a human. That is the trade-off the business needs: much more spam stopped without adding moderators, and without silently removing real reviews.

**Launch plan and guardrails**

1. **Shadow mode for 2 weeks:** the AI scores every review, but the rules still decide. Moderators also check a sample of the AI's would-be auto-removals. Go live only if **fewer than 1 in 1,000** auto-removals is genuine.
2. **Auto-remove at 98% only.** Never lower it to save moderator time without re-running the shadow check.
3. **Appeals:** every removed reviewer gets a notice and a one-click appeal that goes to a moderator. Appeal outcomes are tracked and used to retrain.
4. **Keep the advert rules** (links, phone numbers, discount codes): free, explainable, and they catch new advert formats the AI hasn't seen.
5. **Retrain weekly** on the moderators' latest decisions, so new spam wording is learned within days.
6. **Monitor drift:** if the share of reviews in the 50 to 98% "uncertain" band rises sharply, spammers have changed tactics. Alert the team and increase capacity temporarily.
7. **One-click approve** in the moderation tool, since almost half of the queue will be genuine reviews.

**Success metrics:** spam visible on the site down **90%** (measured by weekly sample audits); successful appeals under **0.1%** of removals; no increase in moderator headcount; restaurant complaints about fake reviews down.

**What would change the decision:** genuine reviews being removed in shadow mode, a spike in successful appeals, or spam that the AI can't learn (for example, real customers paid to write real-sounding reviews). Then lower automatic removal and use the AI only to order the moderator queue.
