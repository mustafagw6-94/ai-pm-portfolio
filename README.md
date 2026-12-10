# AI Product Management Portfolio · Mustafa

Small AI products, each built end to end and judged the same way. The question in every project is not "can AI do it?" but **"is it measurably better than the simple alternative, at what cost, and what should the product team do about it?"**

**Website:** [mustafagw6-94.github.io/ai-pm-portfolio](https://mustafagw6-94.github.io/ai-pm-portfolio/)

## Results at a glance

| # | Project | Simple alternative | AI result | Decision |
|---|---|---|---|---|
| 00 | [StockPilot: AI Inventory Agent](00-stockpilot-inventory-agent/) | "Last 4 weeks" reorder rule: 34% forecast accuracy | **84%** forecast accuracy; flagged 26 of 26 stock-outs 9 weeks early | Pilot with one brand; a person approves every order |
| 01 | [Customer Review Analysis](01-customer-review-analysis/) | Keyword rules + star ratings: 60% theme accuracy, wrong roadmap | **100%** theme accuracy (upper bound), right roadmap | Ship as a weekly PM report; AI recommends, PM decides |
| 02 | [Smart FAQ Search](02-smart-faq-search/) | Keyword search: right article first 48% | **70%** right first, **90%** in top 3 | Ship top 3 results via A/B test; "Contact support" always visible |
| 03 | [Support Ticket Routing](03-support-ticket-routing/) | Keyword rules: right team 60%, wrong team 20% | **89%** right team, **3%** wrong team (79% on unseen wording) | Ship AI routing with a confidence cut-off; escalation = AI **or** alarm words, reviewed by a person |
| 04 | [Conversation Recap Assistant](04-conversation-recap/) | Copying key lines: 84% of key facts, old and new values mixed | **100%** of key facts (upper bound), 0 made-up details; checker catches every wrong amount and date | Ship as a draft the agent confirms; automatic fact check on every recap |
| 05 | [Movie Recommendation System](05-movie-recommendations/) | Popularity row: 56% of viewers get a hit; shows 15% of the catalogue | **82%** get a hit; shows **93%** of the catalogue | A/B test a personalised row; keep a "Popular" row too |
| 06 | [Alt-Text Assistant](06-alt-text-assistant/) | CMS default (product name or file name): 0 of 30 good | **29 of 30** good (upper bound); checker catches bad form but not wrong colours | Ship as a draft at upload; people confirm product descriptions |
| 07 | [Spam Review Queue](07-spam-review-queue/) | Spam rules: 50% of spam stopped with today's moderators | **97%** stopped with the same team, 0 genuine reviews removed without a human | Ship AI + advert rules; auto-remove only above 98%; shadow mode first |

All data is synthetic, with known answers planted so every result can be checked. Each case study says what would change on real data.

## How every project is written

1. **Problem**: who has it and what it costs today
2. **Prototype**: what was built
3. **Baseline**: the simple non-AI approach it has to beat
4. **Results**: measured side by side, with trade-offs and limitations
5. **Product decision**: ship, don't ship, or ship with guardrails

## All projects

| # | Project | Comparison | Status |
|---|---|---|---|
| 00 | [StockPilot: AI Inventory Agent](00-stockpilot-inventory-agent/) | Seasonal forecast + Claude agent vs "last 4 weeks" rule | ✅ Done |
| 01 | [Customer Review Analysis](01-customer-review-analysis/) | Claude tagging vs keyword rules + stars → roadmap | ✅ Done |
| 02 | [Smart FAQ Search](02-smart-faq-search/) | Semantic vs keyword search for a help centre | ✅ Done |
| 03 | [Support Ticket Routing](03-support-ticket-routing/) | AI router (local model) vs keyword rules; when to hand off to a human | ✅ Done |
| 04 | [Conversation Recap Assistant](04-conversation-recap/) | Claude recaps + fact checker vs extractive recap: accuracy, missing details, hallucinations | ✅ Done |
| 05 | [Movie Recommendation System](05-movie-recommendations/) | Item-to-item personalised row vs popularity ranking | ✅ Done |
| 06 | [Alt-Text Assistant](06-alt-text-assistant/) | Claude image descriptions + accessibility checker vs CMS default | ✅ Done |
| 07 | [Spam Review Queue](07-spam-review-queue/) | AI spam model (local) vs rules, at a fixed moderator capacity | ✅ Done |

**Stack:** Python, Claude (Anthropic API), a local embedding model (WordLlama), scikit-learn, numpy and Streamlit. Every project's demo runs without an API key.

## Adding a project

1. Copy [`_template/CASE_STUDY_TEMPLATE.md`](_template/CASE_STUDY_TEMPLATE.md) into a new `NN-project-name/` folder as `README.md`, and add a `RUN.md`.
2. Update both tables above.
3. In `index.html`, find the `PROJECTS` list near the bottom, copy one entry, and change its text. Move the project out of the `NEXT` list.
