"""
Baseline: what a typical shop CMS fills in when nobody writes alt text.
  - product images: the product name (e.g. "Harbour Mug")
  - everything else: the file name, tidied up ("banner_final_v2.png" -> "banner final v2")
It is free, instant and fills every image, which is why many shops rely on it.
"""
from __future__ import annotations

import re

import pandas as pd


def cms_default(row) -> str:
    if isinstance(row.product_name, str) and row.product_name:
        return row.product_name
    name = row.file_name.rsplit(".", 1)[0]
    return re.sub(r"[-_]+", " ", name).strip()


def run_baseline(images: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame({"image_id": images.image_id, "base_alt": [cms_default(r) for r in images.itertuples()]})
