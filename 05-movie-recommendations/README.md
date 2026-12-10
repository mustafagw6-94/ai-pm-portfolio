# 05 · Movie Recommendation System

**Show each viewer films they will actually want to watch next, not just what everyone else is watching.**

> ReelNest is a fictional streaming service. Its 300 films (all titles made up), 2,000 viewers and 58,806 views are synthetic. Every viewer has a hidden taste, and their last 5 films are held back as the "future" the recommendations must predict. How to run it: [RUN.md](RUN.md).

---

## 1. Problem

ReelNest's home page has a row of 10 films. Today it shows the **most popular films** the viewer hasn't seen. That is simple and safe, but:

- **Everyone sees the same row.** A viewer who only watches documentaries gets the same blockbusters as everyone else, and scrolls past.
- **Most of the catalogue is invisible.** ReelNest pays to license 300 films, but only the hits ever get shown, so the rest earn nothing.

**Persona:** the PM for discovery on the home page. Their goal is more viewers starting a film from the row (and watching more each month), while making better use of the catalogue they pay for.

**Question this project answers:** does a personalised row predict what viewers watch next better than the popularity list, for which viewers, and what are the trade-offs?

**What a good recommender should handle.** The viewers come in three kinds:

| Kind of viewer | How they watch | Share |
|---|---|---|
| Mainstream | Mostly popular films across many genres | 56% |
| Focused | Strong taste for 1 or 2 genres, popular or not | 34% |
| Niche | Love one small genre (documentaries, anime, horror, animation) | 10% |

A good row should do at least as well as popularity for mainstream viewers, and much better for the others.

## 2. Prototype

A small Python app in three steps:

1. **Learn who watches what together:** for every pair of films, count how many viewers watched both. *"Viewers who watched X also watched Y"*. This is **item-to-item collaborative filtering**, the classic method behind "customers who bought this also bought" rows. It needs no AI service and no API key, and runs in under 1 ms per viewer.
2. **Recommend:** for each film in the viewer's history, find films the same audience also watched, add up the evidence and pick the top 10. Every pick comes with a reason: *"Because you watched The Glass Promise"*. Viewers with no history at all get the popularity list.
3. **Show:** a Streamlit app with four tabs: *Pick a viewer* (their history, both rows side by side, and what they actually watched next), *Popularity vs personalised*, *Discovery dial* and *New viewers*.

Design choices that matter for product quality:
- **A "discovery" setting.** Blockbusters are watched together with everything, so a plain method keeps recommending them. The discovery setting gives smaller films that the viewer's "taste neighbours" love a fair chance. It is a product dial, not just a model setting (see Results).
- **Every pick is explainable.** "Because you watched…" builds trust and lets the viewer correct it ("I didn't like that one").
- **No sensitive data.** It uses only what was watched, not age, location or anything else about the viewer.

Files: [`app/recommenders.py`](app/recommenders.py) (both methods), [`app/evaluate.py`](app/evaluate.py) (scoring), [`app/app.py`](app/app.py) (the app).

## 3. Baseline

The bar to beat is **the popularity list**: the 10 most-watched films the viewer hasn't seen yet ([`app/recommenders.py`](app/recommenders.py)). Many services show exactly this as "Trending" or "Top 10", and it is what new viewers see everywhere.

It is a **strong** baseline, not a straw man: popular films are popular because many people like them, and offline tests often find popularity hard to beat.

Both rows are scored the same way: hide each viewer's last 5 films, recommend 10 using only the earlier history, and count a **hit** if the viewer really watched a recommended film next.

## 4. Results

| | Popularity | Personalised |
|---|---|---|
| **Viewers with at least one hit in their row** | 56% | **82%** |
| Next films predicted (of the 5 hidden per viewer) | 18% | **31%** |
| Hit rate: mainstream viewers | 81% | **84%** |
| Hit rate: focused viewers | 24% | **87%** |
| Hit rate: niche viewers | 23% | **59%** |
| Share of the catalogue ever recommended | 15% | **93%** |
| Picks outside the 30 biggest hits | 1% | **42%** |
| Genres in a row of 10 (variety) | 6.2 | 5.2 |
| Running cost | Free | Free (under 1 ms per viewer) |

**The discovery dial** ([`output/discovery_dial.csv`](output/discovery_dial.csv)):

| Discovery setting | Hit rate | Picks outside the top 30 | Catalogue shown |
|---|---|---|---|
| 0.5 (plain similarity) | 78% | 21% | 69% |
| **0.7 (chosen)** | **82%** | **42%** | **93%** |
| 0.9 | 70% | 74% | 99% |
| 1.0 | 46% | 97% | 95% |

**New viewers** ([`output/cold_start.csv`](output/cold_start.csv)): pretending we only know each viewer's first few films.

| Films known | Popularity | Personalised |
|---|---|---|
| 1 | 40% | **43%** |
| 3 | 42% | **53%** |
| 10 | 46% | **64%** |

**What the numbers mean for a PM**

- **Personalisation wins overall: 82% vs 56% of viewers get a hit**, a 47% relative lift. It predicts about 70% more of what viewers watch next.
- **The win comes from viewers the popularity list ignores.** For mainstream viewers the two are almost tied (84% vs 81%), because the hits *are* their taste. For focused viewers it is 87% vs 24%. These viewers get nothing from a "Top 10" row today, and they are a third of the audience.
- **It puts the whole catalogue to work.** The popularity list only ever shows 15% of the films. The personalised row shows 93%, and 42% of its picks are outside the biggest hits. For a service that pays to license every film, that is the business case beyond clicks.
- **Discovery is a dial with a sweet spot.** At 0.5 the row is still full of blockbusters. At 0.7 it is both more accurate *and* shows far more of the catalogue. Past 0.8, picks become too obscure and accuracy falls fast (46% at 1.0). The PM should own this setting and test it live.
- **It helps from the very first film.** Even knowing one film, personalised beats popularity (43% vs 40%), and the gap grows with every film watched. So there is no need to wait: personalise after the first watch, and use popularity only for brand-new sign-ups.
- **Niche viewers show a content gap, not an algorithm gap.** Personalisation lifts them from 23% to 59%, but they stay the lowest group. They had already watched **93%** of the films in their favourite genre. No algorithm can recommend films ReelNest doesn't have. That is a signal for the content team.
- **The variety cost is small.** A personalised row covers 5.2 genres vs 6.2. Worth watching, but not a filter bubble.

**Trade-offs**

| | Popularity | Personalised |
|---|---|---|
| Cost | Free | Free; recompute the "watched together" table nightly |
| Explainability | "Popular on ReelNest" | "Because you watched X" |
| New viewers | Works from day one | Needs one film; falls back to popularity before that |
| Catalogue use | Top 15% only | 93% of films |
| Risks | Same row for everyone; ignores a third of viewers | Can over-narrow taste; can amplify whatever is already watched together |

**⚠️ Honest limitations.**
- The viewers were simulated from the same kind of taste model the method is good at finding, so the gap is probably **larger than on real data**. Real tastes are messier, and real viewing depends on artwork, trailers and what is new.
- The discovery setting (0.7) was chosen on the same viewers it is scored on, which makes the results **optimistic**.
- Offline "hit rate" is not the same as clicks. A viewer might have watched the hidden film anyway, from search. Only a live A/B test shows whether the row *causes* more viewing.

## 5. Product decision

**Decision: ship the personalised row ("Recommended for you, because you watched…") to viewers with at least one film watched, via an A/B test against the popularity row. Keep a separate "Popular on ReelNest" row, so mainstream viewers lose nothing. Brand-new viewers keep the popularity row until their first watch.**

**Why:** it gives 82% of viewers a relevant film vs 56%, lifts focused and niche viewers the most, and uses 93% of the catalogue instead of 15%, for no running cost. The risks (over-narrow taste, over-promoting obscure films) are handled by the discovery dial and a live test, not by holding back.

**Launch plan and guardrails**

1. **A/B test for 4 weeks**, 50/50. **Main metric:** films started from the home page per viewer per week. **Guard metrics:** total watch time (must not fall) and viewers stopping a film within 10 minutes (must not rise, as that means bad picks).
2. **Test the dial live:** run 0.6, 0.7 and 0.8 as three arms after the main test, and keep the one with the most completed films.
3. **Two rows, not one:** "Recommended for you" first, "Popular on ReelNest" second. Mainstream viewers keep their hits, everyone else finally gets their own row.
4. **Variety guardrail:** at most 4 films of one genre in a row of 10, and at least 1 pick from outside the viewer's top 2 genres.
5. **Let viewers correct it:** a "Not interested" button on each pick, which removes that film's influence from their row.
6. **Content gap report every month:** genres where viewers' top picks are running out (niche viewers had already watched 93% of their genre). Send it to the content licensing team.

**Success metrics:** films started from the home page up **15%**; share of the catalogue watched each month up; no drop in total watch time.

**What would change the decision:** no lift in films started in the A/B test, a rise in films abandoned in the first 10 minutes, or complaints that the row "only shows one kind of thing". If the lift only shows up for focused and niche viewers, ship it to them first and keep popularity for mainstream viewers.
