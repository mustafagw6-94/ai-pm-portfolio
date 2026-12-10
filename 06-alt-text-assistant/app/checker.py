"""
Accessibility checker: automatic rules any alt text can be tested against, without
knowing what is in the image. Based on WCAG 2.2 (success criterion 1.1.1) and common
accessibility guidance.

  looks_like_file_name   "IMG 4471", "banner final v2": meaningless when read aloud
  redundant_prefix       starts with "image of" / "picture of": screen readers already say "image"
  too_long               over 150 characters: tiring to hear; use a long description instead
  repeats_caption        only repeats the product name printed next to the image, so a
                         screen reader user hears it twice and learns nothing new
  too_vague              fewer than 3 words for a product, banner or chart
  button_without_action  an image inside a button that doesn't say what the button does

What it cannot check: whether the description is TRUE (right colour, right numbers),
and whether an image is decorative. Those need the answer key or a person.
"""
from __future__ import annotations

import re

ACTION_WORDS = ("search", "view", "open", "save", "add", "close", "go", "remove", "show", "play", "share")


def issues(alt: str, kind: str, page: str, caption: str) -> list[str]:
    a = (alt or "").strip()
    if a == "":
        return []      # empty alt = "decorative"; whether that is right needs the answer key
    out = []
    low = a.lower()
    if re.search(r"\.(png|jpe?g|gif|svg|webp)\b|\b(img|dsc)[ _-]?\d+|\bfinal\b|\bv\d\b|_", low) or re.fullmatch(r"[a-z]+\d+", low):
        out.append("looks_like_file_name")
    if re.match(r"(an? )?(image|picture|photo|graphic|icon) of\b", low):
        out.append("redundant_prefix")
    if len(a) > 150:
        out.append("too_long")
    cap = re.sub(r",?\s*£\d+(\.\d\d)?$", "", caption or "").strip().lower()
    if cap and low.rstrip(".") == cap:
        out.append("repeats_caption")
    if kind in ("product", "banner", "chart") and len(a.split()) < 3:
        out.append("too_vague")
    if "button" in (page or "").lower() and not low.startswith(ACTION_WORDS):
        out.append("button_without_action")
    return out
