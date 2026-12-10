"""
Generate a synthetic app-store review dataset for FitLoop, a FICTIONAL fitness app.

Why synthetic: we can plant known problems and therefore know the right answer
for every review (the "gold" label). That lets us measure the keyword baseline
and Claude fairly. Real reviews would need weeks of manual labelling first.

Planted story (what a good analysis should discover):
  1. Wearable sync breaks after the v5.2 release on 6 Oct 2026 -> sharp spike.
  2. A price rise on 1 Sep 2026 (7.99 -> 11.99 / month) -> pricing complaints jump.
  3. Requests for an offline mode grow steadily month after month.
  4. Everything else (crashes, battery, login, content, usability) stays flat.

Many reviews are written the way real people write: no obvious keywords,
sarcasm, mixed praise and complaint, and star ratings that do not match the text.

Run:  python scripts/generate_reviews.py
Out:  data/reviews.csv        (what an analyst would receive: no labels)
      data/gold_labels.csv    (the answer key: theme + sentiment per review)
"""
from __future__ import annotations

import random
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

SEED = 7
ROOT = Path(__file__).resolve().parents[1]

# --------------------------------------------------------------------------
# Phrase banks. Each core sentence states the main point of the review.
# The comment "hard" marks phrasing a keyword list is likely to miss or misread.
# --------------------------------------------------------------------------
CORE = {
    "wearable_sync": [
        "My Garmin stopped syncing with the app.",
        "Bluetooth connection to my watch drops every few minutes.",
        "My runs from the watch just don't show up anymore.",                     # hard
        "Did a 10k this morning and the app has no record of it, the watch does.", # hard
        "Heart rate data from my band never comes through now.",                   # hard
        "The watch and the app clearly aren't talking to each other.",             # hard
        "Apple Health integration only imports steps, not my workouts.",
        "Have to unpair and re-pair my Fitbit before every session.",
        "Workouts recorded on my wrist vanish before they reach my phone.",        # hard
        "Sync is stuck on 'waiting for device' forever.",
        "Three weeks of rides missing because the tracker data never arrived.",    # hard
        "Pairing my watch fails every single time.",
        "My workout history only updates if I reinstall, so the wearable link is useless.",  # hard
    ],
    "pricing_subscription": [
        "The subscription went from 7.99 to 11.99 with no new features.",
        "Way too expensive now for what you get.",
        "Love paying 50% more for the exact same app. Great move.",                 # hard (sarcasm)
        "Charged me after I cancelled and support won't refund it.",
        "Half the plans are now behind a paywall.",
        "Can't justify 12 a month when free YouTube workouts exist.",              # hard
        "Was a happy member for years, the new price pushed me out.",              # hard
        "Fantastic, another hike in the monthly fee. Cancelled.",                  # hard (sarcasm)
        "Tried to cancel and the app hides the option three menus deep.",
        "My card was billed twice this month.",
        "Grandfather loyal users in, the increase is insulting.",                  # hard
        "Not worth the money anymore.",
    ],
    "crashes_bugs": [
        "App crashes every time I open the calendar.",
        "Freezes halfway through a workout and I lose everything.",
        "Keeps force closing on Android 15.",
        "The timer just stops counting mid-set.",                                  # hard
        "White screen on launch, have to kill it and reopen.",                     # hard
        "Exercise videos won't load, just spin forever.",
        "Rest timer resets randomly which ruins the session.",                     # hard
        "Get an error message whenever I save a custom routine.",
        "The app quits on its own when I switch to music.",                        # hard
        "Lots of glitches since the last update.",
    ],
    "workout_content": [
        "Would love more variety, I've done every HIIT class twice.",
        "The beginner plans are way too hard for actual beginners.",
        "Trainers are great but there are barely any strength programs.",
        "Same five yoga sessions for months now.",                                 # hard
        "Running plans jump in distance too fast, I got injured.",                 # hard
        "Classes feel repetitive after the first month.",                          # hard
        "Need more low-impact options for people with bad knees.",                 # hard
        "Exercise library is tiny compared to other apps.",
        "Please refresh the routines, they're getting stale.",
    ],
    "usability": [
        "The new layout is confusing, can't find my saved workouts.",
        "Takes six taps to start a session now.",                                  # hard
        "Menus moved around after the redesign and nothing makes sense.",
        "Where did the history tab go?",                                           # hard
        "The interface is cluttered with ads for other plans.",
        "Font is tiny and the buttons are too close together.",                    # hard
        "Hard to navigate, I spend more time searching than training.",
        "Why is the start button hidden under a scroll?",                          # hard
    ],
    "battery_performance": [
        "Drains my battery in an hour.",
        "Phone gets hot whenever the app is open.",
        "Battery usage is ridiculous, 40% in one run.",
        "Super slow to load anything.",
        "Phone is dead before I finish my long run.",                              # hard
        "Lags so badly the videos stutter.",
        "Kills my phone even running in the background.",                          # hard
    ],
    "account_login": [
        "Keeps logging me out every day.",
        "Can't log in, password reset email never arrives.",
        "Lost two years of workout history after switching phones.",               # hard
        "Signed in with Apple and it created a brand new empty account.",
        "Says my email isn't registered even though I pay for it.",                # hard
        "Every update makes me enter my details again.",                           # hard
        "My progress was wiped after the account merge.",                          # hard
    ],
    "feature_request": [
        "Please add an offline mode, I train in a basement gym with no signal.",
        "Would love to download workouts for flights.",                            # hard
        "Wish I could use it without internet on hikes.",
        "Need an option to save classes for when I'm travelling.",                 # hard
        "Add offline downloads and this is a 5-star app.",
        "A dark mode would be nice.",
        "Would love a way to share plans with friends.",
        "Please let me export my data to a spreadsheet.",
        "Can you add rest-day reminders?",
        "Gym has no wifi, so I can't load anything. Let us download sessions.",    # hard
    ],
    "praise": [
        "Best fitness app I've used.",
        "Love the trainers, super motivating.",
        "Helped me lose 8 kilos this year.",
        "Clean, simple and it just works.",
        "Worth every penny.",
        "Great workouts and nice community.",
        "My daily habit now, highly recommend.",
        "Finally an app that keeps me consistent.",
        "Excellent variety of classes.",
        "Got me back into running after years off.",
    ],
}

# Theme-specific extra detail that sometimes follows the core sentence
DETAIL = {
    "wearable_sync": ["Started after the latest update.", "Tried reinstalling, no luck.",
                      "Worked fine until recently.", "Since 5.2 it's been useless."],
    "pricing_subscription": ["Looking at alternatives.", "Will cancel at renewal.",
                             "No email warning about the change either."],
    "crashes_bugs": ["Happens on two different phones.", "Reported it twice already."],
    "workout_content": ["Otherwise the app is solid."],
    "usability": ["The old version was much better."],
    "battery_performance": ["No other app does this."],
    "account_login": ["Support hasn't answered in a week."],
    "feature_request": ["Otherwise love it.", "Would happily pay for this."],
    "praise": ["Thank you!", "Keep it up."],
}

# Positive lead-ins turn a complaint into a mixed review (and trick keyword rules,
# because they often mention workouts or trainers).
POSITIVE_OPENERS = [
    "Love the workouts, but",
    "The trainers are brilliant, however",
    "Been a loyal user for 3 years and",
    "Great app overall, but",
    "Classes are fun, but",
]
NEGATIVE_CLOSERS = ["Fix this please.", "Very frustrating.", "1 star until it's fixed.",
                    "Disappointed.", "Not acceptable for a paid app."]

# Monthly volume per theme (Jun..Nov 2026). This is where the story is planted.
MONTHS = [date(2026, m, 1) for m in range(6, 12)]
VOLUME = {
    "wearable_sync":        [3, 3, 3, 3, 11, 13],
    "pricing_subscription": [2, 2, 2, 10, 8, 7],
    "crashes_bugs":         [4, 4, 4, 4, 5, 4],
    "workout_content":      [4, 4, 4, 3, 3, 3],
    "usability":            [3, 3, 3, 3, 2, 3],
    "battery_performance":  [3, 2, 3, 2, 3, 3],
    "account_login":        [2, 3, 2, 3, 2, 3],
    "feature_request":      [2, 2, 3, 4, 5, 6],
    "praise":               [12, 12, 11, 7, 6, 6],
}


def version_for(d: date) -> str:
    if d < date(2026, 7, 14):
        return "5.0"
    if d < date(2026, 10, 6):
        return "5.1"
    return "5.2"


def stars_for(sentiment: str, rng: random.Random) -> int:
    if sentiment == "positive":
        return rng.choice([5, 5, 5, 4])
    if sentiment == "mixed":
        return rng.choice([3, 3, 4, 4, 2])
    # negative: mostly 1-2, but some people rate 5 "so you read this"
    return rng.choices([1, 2, 3, 5], weights=[55, 30, 8, 7])[0]


def compose(theme: str, d: date, rng: random.Random) -> tuple[str, str]:
    """Return (review_text, gold_sentiment)."""
    core = rng.choice(CORE[theme])
    # sync complaints after the release mention the update more often
    if theme == "wearable_sync" and d >= date(2026, 10, 6) and rng.random() < 0.5:
        detail = rng.choice(["Since 5.2 it's been useless.", "Started after the latest update."])
    elif rng.random() < 0.4:
        detail = rng.choice(DETAIL[theme])
    else:
        detail = ""

    if theme == "praise":
        return " ".join(x for x in [core, detail] if x), "positive"

    if theme == "feature_request":
        frustrated = rng.random() < 0.25
        closer = rng.choice(NEGATIVE_CLOSERS[:2]) if frustrated else ""
        return " ".join(x for x in [core, detail, closer] if x), ("negative" if frustrated else "mixed")

    if rng.random() < 0.3:  # mixed review: praise first, then the complaint
        opener = rng.choice(POSITIVE_OPENERS)
        text = f"{opener} {core[0].lower() + core[1:]}"
        return " ".join(x for x in [text, detail] if x), "mixed"

    closer = rng.choice(NEGATIVE_CLOSERS) if rng.random() < 0.35 else ""
    return " ".join(x for x in [core, detail, closer] if x), "negative"


def main() -> None:
    rng = random.Random(SEED)
    rows = []
    for theme, counts in VOLUME.items():
        for month, n in zip(MONTHS, counts):
            days_in_month = ((month.replace(day=28) + timedelta(days=4)).replace(day=1) - month).days
            for _ in range(n):
                d = month + timedelta(days=rng.randrange(days_in_month))
                if theme == "wearable_sync" and month.month == 10:
                    d = date(2026, 10, rng.randint(6, 31))  # spike starts at the release
                text, sentiment = compose(theme, d, rng)
                rows.append({"date": d, "theme": theme, "sentiment": sentiment, "text": text})

    rng.shuffle(rows)
    rows.sort(key=lambda r: r["date"])
    for i, r in enumerate(rows, 1):
        r["review_id"] = f"R{i:04d}"
        r["stars"] = stars_for(r["sentiment"], rng)
        r["app_version"] = version_for(r["date"])
        r["platform"] = rng.choice(["iOS", "iOS", "Android"])

    df = pd.DataFrame(rows)
    (ROOT / "data").mkdir(exist_ok=True)
    df[["review_id", "date", "platform", "app_version", "stars", "text"]].to_csv(
        ROOT / "data" / "reviews.csv", index=False)
    df[["review_id", "theme", "sentiment"]].rename(
        columns={"theme": "gold_theme", "sentiment": "gold_sentiment"}).to_csv(
        ROOT / "data" / "gold_labels.csv", index=False)
    print(f"Wrote {len(df)} reviews to data/reviews.csv and data/gold_labels.csv")
    print(df["theme"].value_counts().to_string())


if __name__ == "__main__":
    main()
