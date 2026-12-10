# 01 · Customer Review Analysis

**Turn customer feedback into an actionable product roadmap.**

> FitLoop is a fictional fitness app. The 237 app-store reviews (June to November 2026) are synthetic, with known problems planted in them, so every answer can be checked. How to run it: [RUN.md](RUN.md).

---

## 1. Problem

FitLoop gets hundreds of app-store reviews a month. The PM reads a handful, the loudest ones get escalated, and the roadmap is set on gut feel. Two things go wrong:

- **Slow:** reading and tagging 1,000 reviews by hand takes about **5.6 hours** (20 seconds each).
- **Wrong signal:** quick fixes like keyword searches miscount themes. A theme that looks big can just be a common word.

**Persona:** a product manager planning the next quarter. They need to know which problems are biggest, which are growing, and what exactly users are complaining about.

**Question this project answers:** can an AI model tag reviews well enough to drive roadmap priorities, and is it clearly better than the cheap keyword approach teams already use?

**What a good analysis should find.** Three things were planted in the data:
1. Wearable sync breaks after the v5.2 release on 6 Oct. Weekly complaints jump more than fourfold.
2. The price goes up on 1 Sep (7.99 to 11.99 a month). Pricing complaints jump.
3. Requests for offline workouts grow every month.

## 2. Prototype

A small Python app (the same stack as StockPilot) that runs in three steps:

1. **Label:** Claude (Opus 5.5) reads reviews in batches of 25. For each one it returns a **theme** (one of 9: wearable sync, crashes, pricing, workout content, usability, battery, account, feature request, praise), a **sentiment** (positive, mixed or negative) and a **short issue description**, e.g. *"Garmin not syncing since 5.2"*. The answer always comes back in a fixed format, so it can be scored automatically.
2. **Prioritise:** each theme gets a score: `recent mentions × pain × trend`.
   - *Recent mentions*: reviews in the last 8 weeks.
   - *Pain*: negative counts 1, mixed counts 0.5.
   - *Trend*: how much faster it is growing than before.

   The top 2 themes go in **Now**, the next 2 in **Next**, and the rest in **Later**.
3. **Show:** a Streamlit app with four tabs: Roadmap, AI vs baseline, Review explorer (every disagreement), and Try a review (paste one in and see both methods' answers).

The prompt has four rules that matter for product quality:
- The complaint wins over praise.
- Judge meaning, not keywords.
- Sarcasm is negative.
- A broken feature is a bug, not a feature request.

Files: [`app/ai_classifier.py`](app/ai_classifier.py), [`app/roadmap.py`](app/roadmap.py), [`app/app.py`](app/app.py).

## 3. Baseline

The bar to beat is what many teams do today: **keyword rules plus star ratings** ([`app/baseline.py`](app/baseline.py)).

- **Theme:** count keyword hits per theme (e.g. "sync", "garmin", "bluetooth" for wearable sync) and pick the top one. With no hits, a 4 or 5-star review counts as praise and the rest are left untagged.
- **Sentiment:** from stars only. 4 to 5 is positive, 3 is mixed, 1 to 2 is negative.

It is free, instant and fully explainable. It is a fair baseline, not a straw man.

Both methods are scored against an **answer key**: the theme and sentiment that were planted in each review. The same roadmap formula runs on the answer key, the baseline and Claude, so we can see whether each method would have led the PM to the right priorities.

## 4. Results

| | Keyword baseline | Claude |
|---|---|---|
| Theme accuracy | **60%** | **100%** ⚠️ |
| Sentiment accuracy | 77% | 96% |
| Reviews left untagged | 20 (8%) | 0 |
| Sync complaints found (of 36) | 28 | 36 |
| Unhappy reviews read as happy (5 stars, angry text) | 6 | 0 |
| Roadmap "Now" matches the answer key | ❌ (pricing pushed to Next) | ✅ |
| Cost per 1,000 reviews (estimate) | $0 | ~$1.02 on Opus 5.5, ~$0.03 on Haiku 5.5 |

**What the numbers mean for a PM**

- **The baseline is not useless.** It still put wearable sync at #1, and its top 3 contains the right themes. A keyword alarm would have caught the v5.2 incident.
- **It gets the order and size wrong.** It ranked feature requests above pricing in *Now*. It sent the pricing problem, the one driving cancellations, to *Next*. It also counted **69 "workout content" reviews when there were 21**, because "workout" appears in reviews about sync, crashes and praise. A PM would have spent a sprint on the wrong thing.
- **Star ratings mislead.** Six angry reviews had 5 stars ("5 stars so you read this"). Mixed reviews ("Love the classes, but…") get 3 to 4 stars and hide real complaints.
- **Claude's extra value is the *what*, not only the *which*.** The baseline can say "sync". Claude says *"Garmin runs not syncing since 5.2"* and *"Fitbit re-pair every session"*. Engineering can act on that directly.
- **Claude's 9 sentiment "misses" are judgement calls.** Example: *"Exercise library is tiny. Otherwise the app is solid."* The answer key says negative and Claude says mixed. Arguably Claude is right. Lesson: write a labelling guide before you build the answer key.

**Trade-offs**

| | Baseline | Claude |
|---|---|---|
| Cost | Free | Very low (pennies to about $1 per 1,000 reviews) |
| Speed | Instant | Minutes per batch, fine for a weekly report |
| Explainability | Every tag traces to a keyword | Gives a reason (issue text) but is not rule-based |
| Upkeep | Keyword lists go stale as language changes | The prompt and theme list need versioning and re-testing |
| Risk | Quietly miscounts | Can be confidently wrong; needs spot-checks |

**⚠️ Honest limitation.** Claude's saved labels were made by Claude in the same build session that wrote the synthetic reviews. So 100% theme accuracy is an **upper bound**, not a real-world number. For an independent score, run `python app/ai_classifier.py` with an API key. The real test is 200 hand-labelled *real* reviews. Expect the number to come down.

## 5. Product decision

**Decision: ship AI tagging as a weekly "Voice of the Customer" roadmap input for the PM team. AI recommends, the PM decides. Keep the keyword rules as a free real-time alarm.**

**Why:** the AI turns about 5.6 hours of reading into a report in minutes, for about $1 per 1,000 reviews. It fixes the two baseline failures that would have changed the roadmap: the wrong order in *Now* and a 3× over-count of one theme. The cost is too small to matter. The real risks are trust and drift, so the launch plan is built around those.

**FitLoop roadmap from this analysis**

| Bucket | Theme | Action |
|---|---|---|
| **Now** | Wearable sync (score 66, fastest-growing theme since v5.2) | Treat as an incident: roll back or hotfix the v5.2 sync change; message affected users |
| **Now** | Pricing & subscription (score 23, ×1.9) | Make cancelling easy, fix double billing, test loyalty pricing for existing members |
| **Next** | Offline workouts (growing every month) | Discovery sprint on downloadable sessions (gyms, flights, hikes) |
| **Next** | Workout content | Add low-impact and strength programs; fix beginner plan difficulty |
| **Later** | Battery, usability, crashes, login | Flat trends; handle through the normal bug backlog |

**Launch plan and guardrails**

1. **Before launch:** hand-label 200 real reviews and run both methods on them. Go live only if Claude scores **at least 85% theme accuracy** and beats the baseline by **15 points or more**.
2. **Model choice:** start on Opus 5.5. Then run Haiku 5.5 on the same 200 reviews and switch if it is within 3 points, since it is about 30× cheaper.
3. **Every week:** the PM spot-checks 25 random tags. If agreement drops below 90%, pause and re-test the prompt.
4. **Never automatic:** the AI does not create tickets or change the roadmap on its own. It produces a ranked list with evidence quotes for the PM.
5. **Success metrics:** time to weekly insight (5.6 h → under 30 min); sync complaints back to the pre-v5.2 level within 4 weeks of the fix; pricing complaints falling after the cancellation fix.

**What would change the decision:** real-world accuracy under 85%, PMs ignoring the report, or a new theme that the fixed theme list hides. The last one is why a monthly "anything new?" review of the untagged and low-confidence reviews is planned.
