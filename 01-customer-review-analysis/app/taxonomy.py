"""The shared vocabulary: which themes a review can belong to and what each means.

Both the keyword baseline and Claude use exactly these labels, so their results
can be compared like for like against the hand-checked answers.
"""

THEMES = {
    "wearable_sync": "Watch, band or phone-health data not syncing or connecting",
    "crashes_bugs": "App crashes, freezes, errors or features that stop working",
    "pricing_subscription": "Price, subscription, billing, paywall, refunds or cancelling",
    "workout_content": "Quality, variety or difficulty of workouts, programs and trainers",
    "usability": "Hard to find things, confusing navigation, layout or redesign",
    "battery_performance": "Battery drain, phone heating, slowness or lag",
    "account_login": "Logging in, being logged out, passwords, lost history or account data",
    "feature_request": "Asks for something new the app does not do yet (e.g. offline mode)",
    "praise": "General positive feedback with no specific problem or request",
}

SENTIMENTS = ["positive", "mixed", "negative"]

# Plain-English names for charts and tables
THEME_NAMES = {
    "wearable_sync": "Wearable sync",
    "crashes_bugs": "Crashes & bugs",
    "pricing_subscription": "Pricing & subscription",
    "workout_content": "Workout content",
    "usability": "Usability / navigation",
    "battery_performance": "Battery & performance",
    "account_login": "Account & login",
    "feature_request": "Feature requests",
    "praise": "General praise",
}
