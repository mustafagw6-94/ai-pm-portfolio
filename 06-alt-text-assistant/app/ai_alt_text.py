"""
AI prototype: Claude looks at each image (with the page context the CMS already has)
and writes alt text, or returns an empty string for purely decorative images.

Needs Anthropic credentials: run `ant auth login` or set ANTHROPIC_API_KEY.
Without credentials the app uses the saved alt text in output/ai_alt_text.csv.

Run on every image:  python app/ai_alt_text.py
"""
from __future__ import annotations

import base64
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
MODEL = "claude-opus-5-5"   # cheaper option to compare: "claude-haiku-5-5"

SYSTEM_PROMPT = """You write alt text for images on Fernway Home, an online homeware shop, \
so that people using screen readers get the same information as everyone else.

You get the image and its context: the page, the product name and the caption shown next to it.
Return JSON: {"decorative": true|false, "alt": "..."}.

Rules:
- Decorative images (dividers, background patterns, flourishes that carry no information): \
decorative = true and alt = "".
- Product images: say what the item is and what it looks like (colour, pattern, material, shape). \
Don't just repeat the product name or price; the caption already says that.
- Text in the image (banners): include all of the text, in normal sentence case.
- Charts: name the chart type and topic, then give the main takeaway and the key numbers.
- Icons inside buttons: say what the button does ("Search", "View basket, 3 items"), not what the icon looks like.
- Never start with "Image of" or "Picture of". Keep it under 150 characters. For charts, give the \
takeaway only; the full numbers belong in a data table under the chart.
"""

SCHEMA = {"type": "object", "properties": {"decorative": {"type": "boolean"}, "alt": {"type": "string"}},
          "required": ["decorative", "alt"], "additionalProperties": False}


def write_alt(client, image_path: Path, page: str, product: str, caption: str, model: str = MODEL) -> str:
    data = base64.standard_b64encode(image_path.read_bytes()).decode()
    context = f"Page: {page}\nProduct name: {product or '-'}\nCaption next to image: {caption or '-'}"
    response = client.messages.create(
        model=model,
        max_tokens=300,
        system=SYSTEM_PROMPT,
        output_config={"effort": "low", "format": {"type": "json_schema", "schema": SCHEMA}},
        messages=[{"role": "user", "content": [
            {"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": data}},
            {"type": "text", "text": context},
        ]}],
    )
    if response.stop_reason == "refusal":
        raise RuntimeError("Claude declined this image; write the alt text by hand.")
    out = json.loads(next(b.text for b in response.content if b.type == "text"))
    return "" if out["decorative"] else out["alt"].strip()


if __name__ == "__main__":
    import anthropic

    client = anthropic.Anthropic()
    images = pd.read_csv(ROOT / "data" / "images.csv", keep_default_na=False)
    rows = []
    for r in images.itertuples():
        rows.append({"image_id": r.image_id, "ai_alt": write_alt(client, ROOT / "data" / "images" / r.file_name,
                                                                 r.page, r.product_name, r.caption_next_to_image)})
        print(f"  {r.image_id} done", file=sys.stderr)
    pd.DataFrame(rows).to_csv(ROOT / "output" / "ai_alt_text.csv", index=False)
    print("Saved output/ai_alt_text.csv")
