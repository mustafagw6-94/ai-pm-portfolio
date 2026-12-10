# 02 · Smart FAQ Search

**Help customers find the right help article even when they don't use the "right" words.**

> ShopNest is a fictional online shop. Its 52 help-centre articles and 206 customer questions are synthetic. Every question has a planted correct article (or none), so every search result can be checked. How to run it: [RUN.md](RUN.md).

---

## 1. Problem

ShopNest's help centre has a search box. Customers type how they talk ("money back when", "my card keeps getting rejected"), but the articles are written in company language ("When will I get my refund?", "Why was my payment declined?"). When the words don't match, the search shows the wrong article or nothing at all, and the customer opens a chat or sends an email.

- **Cost:** every failed search that turns into a support contact costs about **£4**. At 20,000 searches a month, small changes in search quality are worth tens of thousands of pounds a year.
- **Hidden failure:** a search that shows the *wrong* article looks like success in the dashboard (the customer clicked something), but they leave confused or act on the wrong policy.

**Persona:** the PM who owns self-service support. Their goal is more customers solving their own problem and fewer support contacts, without customers getting wrong answers.

**Question this project answers:** does search that matches by *meaning* (semantic search) find the right article more often than search that matches *words* (keyword search), and is it safe to ship?

**What a good search should do.** The 206 test questions are written five ways:

| Type | Example | Count |
|---|---|---|
| Keyword: same words as the article | "How long does delivery take?" | 52 |
| Short: 2 to 4 words, how people really type | "money back when" | 52 |
| Typo: spelling mistakes | "i was chargde tiwce" | 25 |
| Paraphrase: same need, different words | "It's cheaper on another website, will you lower yours?" | 52 |
| No answer: nothing in the help centre covers it | "Do you offer gift wrapping?" | 25 |

For the first four, the right article should come first. For the last one, the right move is to say "no good match, contact support" instead of guessing.

## 2. Prototype

A small Python app in three steps:

1. **Index:** every help article is turned into an *embedding*, a list of 256 numbers that captures what the text means. Texts with similar meaning get similar numbers, even with no words in common. The model is **WordLlama** (16 MB). It runs on a normal laptop with **no API key, no internet and no cost**, and searches take under 1 millisecond.
2. **Search:** the customer's question gets the same treatment, and articles are ranked by how close their meaning is. A **confidence cut-off** decides when to show "no good match, contact support" instead of a weak guess.
3. **Show:** a Streamlit app with four tabs: *Try a search* (type any question and see all three methods side by side), *Keyword vs semantic* (the scores), *Question explorer* (every miss) and *Help centre* (all 52 articles).

Design choices that matter for product quality:
- **Each article is matched twice:** once on its title (short, question-like) and once on title plus body (more detail). The two scores are averaged. This beat either one alone.
- **A cut-off, not always an answer.** Every method can say "I don't know". The cut-off was chosen to give the most questions a good outcome.
- **A hybrid was tested too:** 70% meaning score plus 30% keyword score. Hybrids often win on sites where people search exact product codes or error messages.

Files: [`app/search.py`](app/search.py) (all three methods), [`app/evaluate.py`](app/evaluate.py) (scoring), [`app/app.py`](app/app.py) (the app).

## 3. Baseline

The bar to beat is the **keyword search most help centres use today** (BM25, the standard ranking behind tools like Elasticsearch and Zendesk search). It ignores filler words, matches word stems ("cancelled" = "cancel"), counts article titles double, and ranks articles by how many rare question words they contain.

It is free, instant, built into every help-centre tool, and easy to explain ("these words matched"). It is a fair baseline, not a straw man.

Both methods are scored against the **answer key** ([`data/gold_answers.csv`](data/gold_answers.csv)): the article each question was written for, or "none".

## 4. Results

| | Keyword search | Semantic search | Hybrid |
|---|---|---|---|
| **Right article first** | 48% | **70%** | 69% |
| Right article in the top 3 | 65% | **90%** | 86% |
| Searches with zero results | 20 | 0 | 0 |
| Right first: questions in article words | 92% | **100%** | 100% |
| Right first: short questions | 42% | **69%** | 65% |
| Right first: questions with typos | 48% | **80%** | 80% |
| Right first: paraphrased questions | 8% | **37%** | 37% |
| Unanswerable questions correctly sent to support | **52%** | 24% ⚠️ | 8% |
| Wrong article shown (questions that have an answer, with cut-off) | 37% | **27%** | 31% |
| Support contacts a month (estimate) | 4,200 | **2,384** | 2,472 |
| Running cost | Free | Free (local model) | Free |
| Speed per search | under 1 ms | under 1 ms | under 1 ms |

*Support contacts estimate: 20,000 searches a month × share of searches without the right article first × 40% of those contacting support. At £4 a contact, semantic search saves about **1,800 contacts a month, roughly £87,000 a year**. These are assumptions to show scale, not measurements.*

**What the numbers mean for a PM**

- **Semantic search wins clearly where it matters most.** Customers rarely type the article title. On short questions, typos and paraphrases, semantic search finds the right article first far more often. Keyword search returned nothing at all for 14 questions that did have an answer, mostly short ones and typos.
- **It does not lose anything on the easy cases.** When customers use the article's own words, semantic search still gets 100%.
- **Top 3 is the real story: 90%.** Even when semantic search doesn't put the right article first, it is usually second or third. *"Is shipping free or do I pay extra?"* ranks the returns-cost article first and the delivery-cost article second. **How many results you show is a product decision as important as the model.**
- **The new risk: it never says "I don't know".** Keyword search accidentally finds nothing for many unanswerable questions, which sends the customer to support. That is the right outcome. Semantic search always finds *something* that sounds close: *"Do you offer gift wrapping?"* confidently returns *"Can I return a gift?"*. It caught only 24% of unanswerable questions. This is the main guardrail to design for.
- **Paraphrases are still hard for a small model.** 37% right first (77% in the top 3) is a big jump from 8%, but it is the weakest area. *"I sent the parcel back a week ago, where's my money?"* still misses the refund-timing article. A larger embedding model is the obvious next experiment.
- **Hybrid didn't help here.** ShopNest's questions have few exact terms (product codes, error numbers) where keyword matching shines. On this data the hybrid adds complexity for no gain. It is worth re-testing on a site where people search by product name or SKU.

**Trade-offs**

| | Keyword | Semantic |
|---|---|---|
| Cost | Free | Free with a local model; pennies a month with a hosted one |
| Speed | Instant | Instant (under 1 ms with this model) |
| Explainability | "These words matched" | Similarity score only; harder to explain a miss |
| Upkeep | Synonym lists to maintain by hand | Re-index articles when they change (automatic) |
| Failure mode | Finds nothing, so the customer goes to support | Finds something plausible but wrong |

**⚠️ Honest limitations.**
- The questions and articles were written in the same build session. Paraphrases were written on purpose to avoid the article's words, which may make keyword search look worse than on real traffic, where many searches copy article wording.
- The article-matching method (title plus full text) and the cut-offs were chosen on the same 206 questions they are scored on, so the numbers are **optimistic**.
- The impact estimate uses the test-question mix. Real traffic will have a different mix.

The real test is **500 questions from real search logs, labelled by the support team**. Expect the gap to shrink, but the direction to hold.

## 5. Product decision

**Decision: ship semantic search to the help centre, showing the top 3 articles, with a "Contact support" option always visible. Run it as an A/B test against keyword search before full rollout. Don't ship the hybrid.**

**Why:** it finds the right article first in 70% of searches vs 48%, and in the top 3 in 90% vs 65%. That cuts estimated support contacts by about 40% at no running cost. The new risk (confident wrong answers to questions the help centre can't answer) is handled by the design below, not by the model.

**Launch plan and guardrails**

1. **Before launch:** label 500 real search-log questions. Go ahead only if semantic search puts the right article in the top 3 for **at least 80%** of them and beats keyword search by **10 points or more**.
2. **Show three results, not one.** Top 3 is where semantic search is strongest (90%). Never show a single "instant answer" until right-first accuracy is above 85%.
3. **"Contact support" always visible** under the results, so a confident wrong match never traps a customer.
4. **A/B test for 4 weeks**, 50/50 split. Main metric: share of searches followed by a support contact within 24 hours. Guard metric: "Was this helpful? No" clicks must not rise.
5. **Weekly content-gap report:** searches that were low-confidence, marked "not helpful" or followed by a support contact, grouped by meaning. Confidence alone is not enough: *"Do you offer gift wrapping?"* scored high and was still wrong. Many of these are questions the help centre doesn't answer yet ("gift wrapping", "opening hours", "physical store"). The support content team writes the missing articles. This turns the model's weakness into a content roadmap.
6. **Next experiment:** test a larger embedding model on the paraphrase questions (37% right first today). Adopt it if it adds 10 points or more without making search slower than 200 ms.

**Success metrics:** support contacts from search down **30%**; zero-result searches down to under **1%**; "helpful" rate up; content-gap articles published every month.

**What would change the decision:** real-log accuracy below 80% in the top 3, a rise in "not helpful" clicks during the A/B test, or customers acting on wrong articles (e.g. returns sent outside policy). If customers search mostly by product name or order number, re-test the hybrid before choosing.
