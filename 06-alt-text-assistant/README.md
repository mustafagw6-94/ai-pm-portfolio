# 06 · Alt-Text Assistant

**Write a useful description for every image on the shop, so people using screen readers get the same information as everyone else, and check each one for accessibility.**

> Fernway Home is a fictional online homeware shop. Its 30 images (product shots, promo banners, charts, button icons and decorations) were drawn by a script, so exactly what is in each one is known. That lets every alt text be checked automatically. How to run it: [RUN.md](RUN.md).

---

## 1. Problem

*Alt text* is the short description a screen reader reads aloud in place of an image. Blind and partially sighted shoppers depend on it. Fernway adds about 1,500 new images a month, and nobody has time to describe them, so the shop's CMS fills in a default:

- **Product photos** get the product name: *"Harbour Mug"*. The shopper hears the name twice (it is also the caption) and never learns it is teal.
- **Banners** get the file name: *"banner final v2"*. The shopper never hears that there is a 30% sale ending Sunday.
- **Button icons** get *"icon search"* instead of *"Search"*. **Decorative dividers** get read out (*"divider wave"*), which is noise.

Missing or useless alt text is the most common accessibility failure on the web. It shuts out customers and is a legal risk under accessibility laws such as the UK Equality Act and the European Accessibility Act.

**Persona:** the PM for the shop's content tools. Their goal is that every image has alt text that meets accessibility guidance (WCAG), without slowing down the content team.

**Question this project answers:** can AI write alt text that is clearly better than the CMS default, and can we check it automatically?

**What good alt text looks like, by kind of image:**

| Kind | Count | Good alt text | CMS default |
|---|---|---|---|
| Product | 12 | "Teal ceramic mug with a round handle." | "Harbour Mug" |
| Banner with text | 6 | "Winter sale: 30% off all cushions. Ends Sunday." | "banner final v2" |
| Chart | 4 | "Pie chart of why customers returned items in 2026: wrong size 42%, …" | "returns pie" |
| Icon in a button | 4 | "View basket, 3 items" | "icon basket" |
| Decorative | 4 | *(empty, so the screen reader skips it)* | "divider wave" |

## 2. Prototype

A small Python app in three steps:

1. **Describe:** Claude (Opus 5.5) looks at each image together with what the CMS already knows (the page, the product name, the caption next to it). It returns alt text, or marks the image as decorative with empty alt text.
2. **Check:** an automatic **accessibility checker** tests every alt text against six rules based on WCAG guidance: no file names, no "image of…", under 150 characters, doesn't just repeat the caption, not too vague, and buttons say what they do.
3. **Show:** a Streamlit app with four tabs: *Image gallery* (every image with both alt texts and a verdict), *CMS default vs AI*, *Check your own alt text* (type one in and test it) and *Blind spots*.

The prompt has five rules that matter for product quality:
- Decorative images get empty alt text, so screen readers skip them.
- Products: say what it looks like (colour, pattern, material). The caption already gives the name.
- Banners: include all the text in the image.
- Charts: the takeaway, not every number. The full numbers belong in a data table under the chart.
- Buttons: say what the button does, not what the icon looks like.

Files: [`app/ai_alt_text.py`](app/ai_alt_text.py) (prompt), [`app/checker.py`](app/checker.py) (accessibility checker), [`app/evaluate.py`](app/evaluate.py) (scoring), [`app/app.py`](app/app.py) (the app).

## 3. Baseline

The bar to beat is **the CMS default** ([`app/baseline.py`](app/baseline.py)): the product name for product images, and the tidied-up file name for everything else. This is what many shop platforms do when nobody writes alt text. It is free, instant and fills every image, so a dashboard shows "100% of images have alt text".

Both methods are scored two ways:
- **The accessibility checker:** rules that need no knowledge of the image.
- **The answer key** ([`data/answer_key.csv`](data/answer_key.csv)): what each alt text must mention (object, colour, banner text, chart takeaway, button action), and whether it should be empty.

An alt text is **good** if it passes both.

## 4. Results

| | CMS default | Claude |
|---|---|---|
| **Good alt text** (passes checker and answer key) | **0 of 30** | **29 of 30** ⚠️ |
| Passes the accessibility checker | 5 of 30 | 29 of 30 |
| Required details mentioned | 27% | 100% |
| Products described (colour, pattern, material) | 0 of 12 | 12 of 12 |
| Banner text included | 0 of 6 | 6 of 6 |
| Charts with the takeaway | 0 of 4 | 3 of 4 (one too long) |
| Buttons that say what they do | 0 of 4 | 4 of 4 |
| Decorative images left empty | 0 of 4 | 4 of 4 |
| Cost per 1,000 images (estimate) | $0 | ~$5.60 on Opus 5.5, ~$0.14 on Haiku 5.5 |

**What the checker found in the CMS default:** 14 too vague (*"hero delivery"*), 12 that only repeat the caption (*"Harbour Mug"*), 4 buttons that don't say what they do (*"x"*), 3 file names (*"banner final v2"*).

**The checker's blind spot.** Each of Claude's 12 product descriptions was given the **wrong colour** on purpose (*"Teal ceramic mug"* → *"Red ceramic mug"*). The checker flagged **0 of 12**. A well-written but false description passes every rule.

*Monthly estimate: 1,500 new images × 90 seconds to write alt text by hand = 37.5 editor hours. Checking an AI draft takes about 20 seconds: 8.3 hours. Claude costs about $8.40 a month on Opus 5.5 or $0.21 on Haiku 5.5. These are assumptions to show scale, not measurements.*

**What the numbers mean for a PM**

- **"Every image has alt text" can mean "no image has useful alt text".** The CMS default fills 30 of 30 images and gets 0 right. Coverage is the wrong metric. Measure quality.
- **The biggest wins are banners and buttons.** A screen reader user hearing *"banner final v2"* misses the sale entirely. One hearing *"x"* doesn't know how to close a pop-up. These are fixed by Claude every time, and they directly affect whether the customer can buy.
- **Decorative images are a judgement call the AI gets right.** All 4 dividers and patterns were left empty, so screen readers skip them. The CMS default reads every one aloud.
- **Charts need a different format, not just better text.** One chart description ran to 165 characters, over the 150 limit, because it tried to read out the numbers. The fix is a product change: show a short takeaway as alt text and put the numbers in a data table under the chart.
- **Automatic checks catch bad *form*, not wrong *facts*.** The checker is excellent at catching file names, vague text and missing button actions, but it can't tell a teal mug from a red one. Wrong colours matter for shoppers deciding what to buy, so product descriptions need a human check.

**Trade-offs**

| | CMS default | Claude + checker |
|---|---|---|
| Cost | Free | About $5.60 per 1,000 images (Opus), pennies on Haiku |
| Speed | Instant | A few seconds per image, at upload |
| Quality | Fills the field, rarely useful | Useful and specific |
| Risk | Screen reader users miss information | A confident but wrong detail (e.g. colour) |
| Upkeep | None | Prompt and checker rules versioned and re-tested |

**⚠️ Honest limitations.**
- Claude's saved alt text was written in the same build session that drew the images. So 29 of 30 is an **upper bound**, not a real-world number. For an independent score, run `python app/ai_alt_text.py` with an API key.
- The images are simple flat illustrations, much easier than real product photos (lighting, textures, models, several items in one shot). Expect more mistakes on real photos, especially colours and materials.
- "Good" here means it meets the answer key and the rules. The real test is whether screen reader users find it useful.

The real test is **200 real Fernway images**, alt text reviewed by an accessibility specialist, plus a session with 5 screen reader users shopping the site.

## 5. Product decision

**Decision: ship AI alt text as a draft filled in at upload, with the accessibility checker running on every image. Banners, buttons and decorative images can go live after the checker passes. Product images need a quick human check before they go live.**

**Why:** the CMS default fails every image, and AI fixes nearly all of them for a few dollars a month. The risk is different by kind of image. A wrong banner or button description is rare, because the text and function are clear. A wrong colour on a product affects what people buy, and the checker can't see it, so a person confirms product descriptions. That is a 20-second check instead of 90 seconds of writing.

**Launch plan and guardrails**

1. **Before launch:** run Claude on 200 real images. An accessibility specialist scores them. Go ahead only if **at least 90%** are rated good and **no** banner leaves out a price, date or condition.
2. **Draft at upload:** when an editor uploads an image, the alt text field is pre-filled by Claude, and checker issues are shown in red. Editors can edit anything.
3. **Human check where facts matter:** product images can't be published until an editor confirms the alt text. Banners, icons and decorative images publish once the checker passes.
4. **Charts get a data table:** change the chart component so every chart has a short alt text plus a visible data table.
5. **Fix the backlog:** run the same process on the existing catalogue, starting with banners and buttons on the checkout path.
6. **Every quarter:** a session with screen reader users, and an audit of 50 random images.

**Success metrics:** share of images passing the checker from **17%** (CMS default today) to **over 95%**; zero checkout-path images failing; editor time per image under 30 seconds; positive feedback from screen reader user sessions.

**What would change the decision:** real-photo accuracy under 90%, editors approving product drafts without reading them, or screen reader users finding the descriptions too long. Then keep AI only for banners, buttons and decorative images, and write product alt text by hand.
