"""
Generate restaurant reviews for Forkcast, a FICTIONAL restaurant review site.

Why synthetic: every review has a planted label (genuine or spam, and which kind),
so spam detection can be scored automatically.

Two sets:
  history  - 4,000 reviews from last month that moderators already checked (the AI learns from these)
  today    - 3,000 new reviews: one day's traffic. About a third use wording never seen in the history.

Kinds of spam (about 15% of reviews):
  promo       - adverts with links, phone numbers or discount codes
  paid_praise - fake 5-star reviews bought by the restaurant: generic, gushing, posted in bursts by new accounts
  attack      - fake 1-star reviews from a competitor, often pointing elsewhere
  gibberish   - off-topic or keyword-stuffed text
Hard genuine cases (should NOT be removed): real reviews that mention a website, a price or a
discount, short reviews, angry reviews, and enthusiastic 5-star reviews from new accounts.

Run:  python scripts/generate_data.py
Out:  data/history_reviews.csv    reviews + the moderator's decision (is_spam)
      data/today_reviews.csv      today's reviews as they arrive (no answers)
      data/gold_labels.csv        answer key for today: is_spam, spam_kind, hard_case, phrasing
"""
from __future__ import annotations

import random
from pathlib import Path

import pandas as pd

SEED = 3
ROOT = Path(__file__).resolve().parents[1]

PLACES = ["Olive & Ash", "The Copper Pot", "Saffron Lane", "Bao Down", "Little Lisbon", "Ember Grill",
          "Nonna's Table", "The Salt Room", "Tandoor Street", "Harbour Fish Bar", "Green Fork", "Pho Real"]
DISH = ["the lamb curry", "the margherita", "the fish and chips", "the ramen", "the tasting menu", "the burger",
        "the pad thai", "the Sunday roast", "the tapas", "the dumplings", "the steak", "the tiramisu"]
FILL = {"dish": DISH, "n": ["20", "25", "40", "45", "15"], "price": ["14", "18", "22", "35", "60"],
        "code": ["EAT50", "FREEMEAL", "VIP2026", "SAVE30"], "site": ["cheap-eats-deals.biz", "bestfood-offers.net",
        "win-dinner-now.co", "tastyvouchers.xyz"], "phone": ["07700 900123", "020 7946 0018", "07700 900456"],
        "other": PLACES, "friend": ["my partner", "my mum", "a friend", "the kids", "colleagues"]}

GENUINE = {
    "seen": [
        "Lovely evening. {dish} was cooked perfectly and the staff were friendly.",
        "Waited {n} minutes for a table even though we had booked. Food was fine once it came.",
        "Came here with {friend} for a birthday. Great atmosphere, slightly noisy.",
        "{dish} was cold and the waiter seemed annoyed when we mentioned it. Won't rush back.",
        "Good value for £{price} a head. Portions are generous.",
        "Decent but overpriced. £{price} for {dish} is a lot for what you get.",
        "Best {dish} I've had in a while. The dessert menu is worth saving room for.",
        "Service was slow but the food made up for it.",
        "Booked through their website, easy process, and they had our table ready on time.",
        "The set lunch is a bargain and the staff remembered us from last time.",
        "Disappointing. Overcooked {dish} and a sticky table.",
        "Really friendly staff, good vegetarian options, will be back.",
    ],
    "new": [
        "We popped in after the cinema. {dish} was tasty but the chips were soggy.",
        "Used the 2-for-1 offer from their newsletter, which was a nice touch. Food was solid.",
        "Honestly the rudest service I have ever had. Food was okay, attitude was not.",
        "Ok.",
        "First review on here! Had to say {dish} was amazing, absolutely loved it.",
        "Prices have gone up since last year but the quality is still there.",
        "Their menu online is out of date, a few dishes were no longer available.",
    ],
}
HARD_GENUINE = {   # genuine reviews that look a bit like spam (website, price, discount, short, angry, new-account praise)
    "Booked through their website, easy process, and they had our table ready on time.",
    "Used the 2-for-1 offer from their newsletter, which was a nice touch. Food was solid.",
    "Honestly the rudest service I have ever had. Food was okay, attitude was not.",
    "Ok.",
    "First review on here! Had to say {dish} was amazing, absolutely loved it.",
    "Their menu online is out of date, a few dishes were no longer available.",
    "Good value for £{price} a head. Portions are generous.",
}
SPAM = {
    "promo": {
        "seen": ["Get {n}% off your next meal with code {code} at {site}",
                 "Hungry? Visit {site} for the best restaurant deals in town!!!",
                 "Call {phone} for catering at half the price. Best deals guaranteed.",
                 "FREE DINNER for two!!! Claim now at {site}"],
        "new": ["Want cheaper dinners? Our app gives {n}% off everywhere, use {code}",
                "Message me on WhatsApp {phone} for exclusive restaurant discounts"],
    },
    "paid_praise": {
        "seen": ["Amazing amazing amazing! Best restaurant ever, 10/10 highly recommend to everyone!",
                 "Perfect food, perfect service, perfect place. Five stars!!!",
                 "Absolutely the best restaurant in the city. Everyone must go here. Highly recommended!",
                 "Wonderful experience, wonderful staff, wonderful food. Will come again and again!"],
        "new": ["Incredible place, truly exceptional in every way, a must visit for all food lovers.",
                "Exceptional quality and outstanding hospitality. Simply the finest dining experience."],
    },
    "attack": {
        "seen": ["Terrible, dirty, overpriced. Go to {other} instead, much better.",
                 "Got food poisoning here. Avoid at all costs. {other} is far better.",
                 "Worst restaurant in town, do not waste your money. Try {other} down the road."],
        "new": ["I heard the kitchen fails hygiene checks every year. Everyone knows {other} is the place to go.",
                "Don't trust the good reviews, they are all fake. {other} is honest and cheaper."],
    },
    "gibberish": {
        "seen": ["best restaurant food cheap food restaurant near me food deals restaurant best",
                 "asdkj lkjasd great great great food food",
                 "Check out my profile for crypto tips, guaranteed returns"],
        "new": ["restaurant restaurant top rated restaurant open now cheap eats near me 2026",
                "Follow me for daily fitness motivation and giveaways"],
    },
}
SPAM_SHARE = {"promo": 0.04, "paid_praise": 0.06, "attack": 0.03, "gibberish": 0.02}


def fill(t, rng):
    for k, opts in FILL.items():
        while "{" + k + "}" in t:
            t = t.replace("{" + k + "}", rng.choice(opts), 1)
    return t[0].upper() + t[1:]


def make(rng, n, allow_new):
    rows = []
    for _ in range(n):
        new = allow_new and rng.random() < 0.35
        ph = "new" if new else "seen"
        r, acc = rng.random(), 0.0
        kind = "genuine"
        for k, s in SPAM_SHARE.items():
            acc += s
            if r < acc:
                kind = k
                break
        if kind == "genuine":
            tmpl = rng.choice(GENUINE[ph])
            text = fill(tmpl, rng)
            stars = 5 if ("amazing" in text or "Best" in text or "Lovely" in text) else rng.choice([1, 2, 3, 4, 5])
            if "Disappointing" in text or "cold" in text or "rudest" in text:
                stars = rng.choice([1, 2])
            age = int(rng.expovariate(1 / 500)) + 1
            if tmpl.startswith("First review"):
                age = rng.randint(0, 3)
            n_reviews = 1 if tmpl.startswith("First review") else rng.randint(1, 60)
            burst = rng.random() < 0.03
            hard = tmpl in HARD_GENUINE
        else:
            text = fill(rng.choice(SPAM[kind][ph]), rng)
            stars = {"paid_praise": 5, "attack": 1}.get(kind, rng.choice([1, 5, 5, 3]))
            # Spam accounts are mostly new with few reviews, but not always (bought or hacked accounts)
            age = rng.randint(0, 5) if rng.random() < 0.75 else int(rng.expovariate(1 / 300)) + 1
            n_reviews = rng.randint(1, 3) if rng.random() < 0.8 else rng.randint(4, 40)
            burst = kind == "paid_praise" and rng.random() < 0.7
            hard = False
        rows.append({"restaurant": rng.choice(PLACES), "stars": stars, "text": text,
                     "account_age_days": age, "account_reviews": n_reviews, "posted_in_burst": burst,
                     "is_spam": kind != "genuine", "spam_kind": "" if kind == "genuine" else kind,
                     "hard_case": hard, "phrasing": "new_phrasing" if new else "seen_phrasing"})
    return pd.DataFrame(rows)


def main():
    rng = random.Random(SEED)
    hist, today = make(rng, 4000, False), make(rng, 3000, True)
    hist.insert(0, "review_id", [f"H{i:05d}" for i in range(1, len(hist) + 1)])
    today.insert(0, "review_id", [f"R{i:05d}" for i in range(1, len(today) + 1)])
    cols = ["review_id", "restaurant", "stars", "text", "account_age_days", "account_reviews", "posted_in_burst"]
    data = ROOT / "data"
    hist[cols + ["is_spam"]].to_csv(data / "history_reviews.csv", index=False)
    today[cols].to_csv(data / "today_reviews.csv", index=False)
    today[["review_id", "is_spam", "spam_kind", "hard_case", "phrasing"]].to_csv(data / "gold_labels.csv", index=False)
    print(f"history {len(hist)} (spam {hist.is_spam.mean():.1%}), today {len(today)} (spam {today.is_spam.mean():.1%})")
    print(today.spam_kind.value_counts().to_string())


if __name__ == "__main__":
    main()
