"""
The review queue: turns a risk ranking into three actions, given how many reviews
the moderators can check in a day.

  remove     removed automatically, nobody looks (only when the method is very sure)
  moderate   sent to a moderator, who decides (moderators are assumed to be right)
  publish    goes live straight away

The moderators' capacity is the key constraint: the riskiest reviews that are not
removed automatically fill the queue until capacity runs out; everything else is published.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

CAPACITY = 150          # reviews the moderation team can check per day (about 5% of daily traffic)
AUTO_REMOVE_AT = 0.98   # AI spam probability at or above which a review is removed without a human


def assign(risk: np.ndarray, auto_remove: np.ndarray, capacity: int) -> np.ndarray:
    """risk: higher = more likely spam. auto_remove: boolean mask. Returns an action per review."""
    action = np.full(len(risk), "publish", dtype=object)
    action[auto_remove] = "remove"
    rest = np.where(~auto_remove)[0]
    order = rest[np.argsort(-risk[rest], kind="stable")]
    action[order[:capacity]] = "moderate"
    return action


def outcomes(action: np.ndarray, is_spam: pd.Series) -> dict:
    spam = is_spam.to_numpy(bool)
    return {
        "spam_removed_automatically": int(((action == "remove") & spam).sum()),
        "spam_caught_by_moderators": int(((action == "moderate") & spam).sum()),
        "spam_published": int(((action == "publish") & spam).sum()),
        "genuine_removed_without_a_human": int(((action == "remove") & ~spam).sum()),
        "genuine_reviews_in_moderator_queue": int(((action == "moderate") & ~spam).sum()),
        "reviews_moderated": int((action == "moderate").sum()),
    }
