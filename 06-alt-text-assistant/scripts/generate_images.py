"""
Generate the 30 images for Fernway Home, a FICTIONAL online homeware shop, plus the answer key.

Why synthetic: every image is drawn by this script, so we know exactly what is in it
(object, colour, text, chart values, whether it is decorative). That lets alt text be
checked automatically. The images are simple flat illustrations, not photos.

Five kinds of image, as found on a real shop page:
  product     - 12 product shots (mug, lamp, cushion...). Alt should say what it is and what it looks like.
  banner      -  6 promo banners with text in the image. Alt must include the text.
  chart       -  4 charts from the "About our service" page. Alt should give the main takeaway.
  icon        -  4 icons inside buttons (search, basket...). Alt should say what the button DOES.
  decorative  -  4 dividers and patterns. Alt should be EMPTY so screen readers skip them.

Run:  python scripts/generate_images.py
Out:  data/images/*.png       the images
      data/images.csv         what the shop's CMS knows: file name, page, kind, product name, caption shown next to it
      data/answer_key.csv     what a good alt text must contain (patterns), and whether it should be empty
"""
from __future__ import annotations

import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
IMG = ROOT / "data" / "images"
FONT = str(Path(matplotlib.__file__).parent / "mpl-data" / "fonts" / "ttf" / "DejaVuSans-Bold.ttf")
BG = (246, 244, 240)

COL = {"teal": (32, 128, 128), "mustard": (214, 167, 42), "grey": (130, 130, 130), "brass": (181, 148, 70),
       "white": (252, 252, 252), "black": (30, 30, 30), "terracotta": (196, 98, 64), "green": (60, 140, 70),
       "navy": (30, 45, 90), "pink": (232, 160, 180), "blue": (60, 110, 190), "cream": (240, 230, 200),
       "yellow": (245, 205, 40), "oak": (176, 128, 74), "orange": (250, 150, 40)}


def canvas(w=800, h=600, bg=BG):
    im = Image.new("RGB", (w, h), bg)
    return im, ImageDraw.Draw(im)


def mug(colour, dots=False):
    im, d = canvas()
    d.rounded_rectangle([250, 180, 500, 470], 30, fill=COL[colour])
    d.ellipse([470, 240, 600, 400], outline=COL[colour], width=28)
    if dots:
        for x in range(280, 480, 45):
            for y in range(210, 450, 45):
                d.ellipse([x, y, x + 16, y + 16], fill=COL["white"])
    d.ellipse([230, 470, 520, 500], fill=(225, 222, 215))
    return im


def lamp(shade, base):
    im, d = canvas()
    d.polygon([(290, 120), (510, 120), (570, 300), (230, 300)], fill=COL[shade], outline=(90, 90, 90))
    d.rectangle([390, 300, 410, 470], fill=COL[base])
    d.ellipse([320, 460, 480, 500], fill=COL[base])
    return im


def plant():
    im, d = canvas()
    for a in range(-60, 70, 20):
        x = 400 + 170 * math.sin(math.radians(a))
        y = 330 - 200 * math.cos(math.radians(a))
        d.line([400, 340, x, y], fill=COL["green"], width=10)
        d.ellipse([x - 35, y - 18, x + 35, y + 18], fill=COL["green"])
    d.polygon([(300, 330), (500, 330), (470, 500), (330, 500)], fill=COL["terracotta"])
    return im


def cushion(colour, stripes=False):
    im, d = canvas()
    d.rounded_rectangle([220, 130, 580, 470], 60, fill=COL[colour])
    if stripes:
        for x in range(260, 560, 60):
            d.rectangle([x, 140, x + 18, 460], fill=COL["white"])
    return im


def towels():
    im, d = canvas()
    for i, c in enumerate(["grey", "white", "blue"]):
        y = 420 - i * 90
        d.rounded_rectangle([220, y, 580, y + 85], 25, fill=COL[c], outline=(180, 180, 180), width=3)
    return im


def clock():
    im, d = canvas()
    d.ellipse([200, 100, 600, 500], fill=COL["white"], outline=COL["black"], width=14)
    for h in range(12):
        a = math.radians(h * 30)
        d.line([400 + 170 * math.sin(a), 300 - 170 * math.cos(a), 400 + 185 * math.sin(a), 300 - 185 * math.cos(a)],
               fill=COL["black"], width=8)
    d.line([400, 300, 400 + 110 * math.sin(math.radians(305)), 300 - 110 * math.cos(math.radians(305))], fill=COL["black"], width=12)
    d.line([400, 300, 400 + 160 * math.sin(math.radians(60)), 300 - 160 * math.cos(math.radians(60))], fill=COL["black"], width=8)
    return im


def candle():
    im, d = canvas()
    d.rectangle([330, 230, 470, 500], fill=COL["cream"], outline=(200, 190, 160), width=3)
    d.line([400, 230, 400, 200], fill=COL["black"], width=4)
    d.ellipse([380, 130, 420, 205], fill=COL["orange"])
    d.ellipse([392, 160, 408, 200], fill=COL["yellow"])
    return im


def vase():
    im, d = canvas()
    for x, y in [(330, 150), (400, 120), (470, 150), (360, 200), (440, 200)]:
        d.line([400, 330, x, y], fill=COL["green"], width=6)
        d.ellipse([x - 28, y - 28, x + 28, y + 28], fill=COL["yellow"])
        d.ellipse([x - 9, y - 9, x + 9, y + 9], fill=COL["orange"])
    d.polygon([(350, 320), (450, 320), (490, 420), (440, 500), (360, 500), (310, 420)], fill=COL["blue"])
    return im


def chair():
    im, d = canvas()
    o = COL["oak"]
    d.rectangle([300, 120, 320, 500], fill=o)
    d.rectangle([480, 120, 500, 500], fill=o)
    for y in (140, 200, 260):
        d.rectangle([300, y, 500, y + 18], fill=o)
    d.rectangle([280, 320, 520, 350], fill=o)
    d.rectangle([290, 350, 310, 500], fill=o)
    d.rectangle([490, 350, 510, 500], fill=o)
    return im


def banner(lines, bg, fg=(255, 255, 255)):
    im, d = canvas(1200, 300, bg)
    big, small = ImageFont.truetype(FONT, 64), ImageFont.truetype(FONT, 34)
    y = 70 if len(lines) > 1 else 115
    for i, t in enumerate(lines):
        f = big if i == 0 else small
        size = 64 if i == 0 else 34
        while d.textlength(t, font=f) > 1120:      # shrink long headlines to fit
            size -= 2
            f = ImageFont.truetype(FONT, size)
        w = d.textlength(t, font=f)
        d.text(((1200 - w) / 2, y), t, font=f, fill=fg)
        y += 95 if i == 0 else 50
    return im


def bar_chart(title, labels, values, unit, fname):
    fig, ax = plt.subplots(figsize=(9, 6), dpi=100)
    ax.bar(labels, values, color="#3c6ebe")
    for i, v in enumerate(values):
        ax.text(i, v + max(values) * 0.02, f"{v}{unit}", ha="center", fontsize=12)
    ax.set_title(title, fontsize=15)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(IMG / fname)
    plt.close(fig)


def line_chart(fname):
    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov"]
    vals = [4.1, 3.8, 4.4, 4.6, 4.9, 5.0, 5.2, 5.1, 5.6, 6.3, 9.8]
    fig, ax = plt.subplots(figsize=(9, 6), dpi=100)
    ax.plot(months, vals, marker="o", color="#3c6ebe", linewidth=2.5)
    ax.set_title("Online orders per month, 2026 (thousands)", fontsize=15)
    ax.annotate("Black Friday", (10, 9.8), xytext=(7.2, 9.3), arrowprops={"arrowstyle": "->"}, fontsize=12)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(IMG / fname)
    plt.close(fig)


def pie_chart(fname):
    fig, ax = plt.subplots(figsize=(9, 6), dpi=100)
    ax.pie([42, 31, 18, 9], labels=["Wrong size", "Changed mind", "Arrived damaged", "Other"],
           autopct="%d%%", colors=["#3c6ebe", "#7fa7e0", "#d6a72a", "#bbbbbb"], textprops={"fontsize": 13})
    ax.set_title("Why customers returned items, 2026", fontsize=15)
    fig.tight_layout()
    fig.savefig(IMG / fname)
    plt.close(fig)


def icon(kind):
    im, d = canvas(160, 160, (255, 255, 255))
    k = COL["black"]
    if kind == "search":
        d.ellipse([30, 30, 100, 100], outline=k, width=10)
        d.line([92, 92, 135, 135], fill=k, width=14)
    elif kind == "basket":
        d.polygon([(25, 60), (135, 60), (120, 130), (40, 130)], outline=k, width=8)
        d.arc([50, 15, 110, 85], 180, 360, fill=k, width=8)
        d.ellipse([105, 5, 155, 55], fill=(200, 40, 40))
        d.text((121, 10), "3", font=ImageFont.truetype(FONT, 32), fill=(255, 255, 255))
    elif kind == "heart":
        d.polygon([(80, 140), (20, 75), (25, 40), (55, 25), (80, 50), (105, 25), (135, 40), (140, 75)], outline=k, width=8)
    elif kind == "close":
        d.line([35, 35, 125, 125], fill=k, width=14)
        d.line([125, 35, 35, 125], fill=k, width=14)
    return im


def decor(kind):
    if kind == "wave":
        im, d = canvas(1200, 60, (255, 255, 255))
        pts = [(x, 30 + 12 * math.sin(x / 30)) for x in range(0, 1200, 4)]
        d.line(pts, fill=(200, 190, 170), width=4)
    elif kind == "dots":
        im, d = canvas(600, 400, (250, 248, 244))
        for x in range(10, 600, 30):
            for y in range(10, 400, 30):
                d.ellipse([x, y, x + 6, y + 6], fill=(225, 218, 205))
    elif kind == "gradient":
        im, d = canvas(1200, 40)
        for x in range(1200):
            c = int(200 + 50 * x / 1200)
            d.line([x, 0, x, 40], fill=(c, 230, 220))
    else:
        im, d = canvas(400, 120, (255, 255, 255))
        d.arc([40, 20, 360, 220], 200, 340, fill=(120, 150, 110), width=5)
        for x in (110, 200, 290):
            d.ellipse([x - 22, 30, x + 22, 60], fill=(120, 150, 110))
    return im


# (file name, kind, page, product name, caption next to the image, draw, must-contain patterns, decorative)
SPECS = [
    ("IMG_4471.jpg", "product", "Product: Harbour Mug", "Harbour Mug", "Harbour Mug, £12", lambda: mug("teal"), [r"mug", r"teal|blue-green|turquoise"], False),
    ("mustard-mug-dots.jpg", "product", "Product: Polka Mug", "Polka Mug", "Polka Mug, £14", lambda: mug("mustard", True), [r"mug", r"mustard|yellow", r"dot|spot"], False),
    ("DSC_0193.jpg", "product", "Product: Lumi Table Lamp", "Lumi Table Lamp", "Lumi Table Lamp, £45", lambda: lamp("grey", "brass"), [r"lamp", r"grey|gray", r"brass|gold"], False),
    ("lamp_white_FINAL.jpg", "product", "Product: Nord Table Lamp", "Nord Table Lamp", "Nord Table Lamp, £39", lambda: lamp("white", "black"), [r"lamp", r"white", r"black"], False),
    ("IMG_5520.jpg", "product", "Product: Fern Planter", "Fern Planter", "Fern Planter, £18", plant, [r"plant|leaves|leafy", r"terracotta|clay|orange-brown", r"pot|planter"], False),
    ("cushion-navy-stripe.jpg", "product", "Product: Sail Cushion", "Sail Cushion", "Sail Cushion, £22", lambda: cushion("navy", True), [r"cushion|pillow", r"navy|dark blue", r"stripe"], False),
    ("IMG_5531.jpg", "product", "Product: Blush Cushion", "Blush Cushion", "Blush Cushion, £20", lambda: cushion("pink"), [r"cushion|pillow", r"pink|blush"], False),
    ("towels.jpg", "product", "Product: Bath Towel Set", "Bath Towel Set", "Bath Towel Set, £30", towels, [r"towel", r"three|3", r"blue", r"grey|gray", r"white"], False),
    ("DSC_0207.jpg", "product", "Product: Station Wall Clock", "Station Wall Clock", "Station Wall Clock, £28", clock, [r"clock", r"white", r"black"], False),
    ("candle_v3.jpg", "product", "Product: Glow Pillar Candle", "Glow Pillar Candle", "Glow Pillar Candle, £9", candle, [r"candle", r"cream|ivory|off-white", r"lit|flame|burning"], False),
    ("IMG_5602.jpg", "product", "Product: Cobalt Vase", "Cobalt Vase", "Cobalt Vase, £24", vase, [r"vase", r"blue|cobalt", r"yellow", r"flower"], False),
    ("chair-oak.jpg", "product", "Product: Oak Dining Chair", "Oak Dining Chair", "Oak Dining Chair, £120", chair, [r"chair", r"wood|oak", r"slat|rail|bar"], False),
    ("banner_final_v2.png", "banner", "Home page", "", "", lambda: banner(["WINTER SALE", "30% off all cushions · Ends Sunday"], (150, 40, 50)), [r"winter sale", r"30%|30 %|30 per", r"cushion", r"sunday"], False),
    ("hero-delivery.png", "banner", "Home page", "", "", lambda: banner(["FREE DELIVERY", "On orders over £50"], (30, 45, 90)), [r"free delivery", r"£50|50 pounds"], False),
    ("banner2.png", "banner", "Home page", "", "", lambda: banner(["NEW IN", "The Stoneware Collection"], (60, 100, 80)), [r"new in", r"stoneware"], False),
    ("cc-banner.png", "banner", "Home page", "", "", lambda: banner(["CLICK & COLLECT", "Ready in 2 hours at any store"], (32, 128, 128)), [r"click & collect|click and collect", r"2 hours|two hours"], False),
    ("giftcards_banner.png", "banner", "Gift cards", "", "", lambda: banner(["GIFT CARDS", "From £10 · Delivered by email"], (214, 167, 42), (30, 30, 30)), [r"gift card", r"£10", r"email"], False),
    ("xmas-last-order.png", "banner", "Home page", "", "", lambda: banner(["LAST ORDER DATE FOR CHRISTMAS", "Order by 20 December for standard delivery"], (30, 30, 30)), [r"christmas", r"20 december", r"standard delivery"], False),
    ("chart1.png", "chart", "About our service", "", "", None, [r"deliver", r"scotland", r"london|fastest|quickest", r"3.1|longest|slowest"], False),
    ("orders_2026.png", "chart", "About our service", "", "", None, [r"order", r"rose|rise|grew|growth|increase|climb", r"november|black friday", r"9.8|9,800|nearly 10"], False),
    ("returns-pie.png", "chart", "About our service", "", "", None, [r"return", r"wrong size", r"42"], False),
    ("chart_stock.png", "chart", "About our service", "", "", None, [r"stock|in stock|availability", r"98|highest", r"lighting|lamp"], False),
    ("icon-search.png", "icon", "Header button", "", "", lambda: icon("search"), [r"^search"], False),
    ("icon-basket.png", "icon", "Header button", "", "", lambda: icon("basket"), [r"basket|bag|cart", r"3|three"], False),
    ("heart.png", "icon", "Product page button", "", "", lambda: icon("heart"), [r"wishlist|save|favourite"], False),
    ("x.png", "icon", "Pop-up button", "", "", lambda: icon("close"), [r"^close"], False),
    ("divider-wave.png", "decorative", "Every page", "", "", lambda: decor("wave"), [], True),
    ("bg_dots.png", "decorative", "Product page", "", "", lambda: decor("dots"), [], True),
    ("gradient_strip.png", "decorative", "Footer", "", "", lambda: decor("gradient"), [], True),
    ("leaf-flourish.png", "decorative", "Blog", "", "", lambda: decor("leaf"), [], True),
]


def main() -> None:
    IMG.mkdir(parents=True, exist_ok=True)
    meta, key = [], []
    for i, (fname, kind, page, pname, caption, draw, must, decorative) in enumerate(SPECS, 1):
        iid = f"I{i:02d}"
        fname = fname.rsplit(".", 1)[0] + ".png"
        if kind == "chart":
            if fname == "chart1.png":
                bar_chart("Average delivery time by region (days)", ["London", "North", "Wales", "Scotland"],
                          [1.5, 2.4, 2.2, 3.1], "", fname)
            elif fname == "orders_2026.png":
                line_chart(fname)
            elif fname == "returns-pie.png":
                pie_chart(fname)
            else:
                bar_chart("Items in stock by department (%)", ["Kitchen", "Lighting", "Textiles", "Furniture"],
                          [94, 98, 91, 86], "%", fname)
        else:
            draw().save(IMG / fname)
        meta.append({"image_id": iid, "file_name": fname, "kind": kind, "page": page,
                     "product_name": pname, "caption_next_to_image": caption})
        key.append({"image_id": iid, "should_be_empty": decorative, "must_mention": " && ".join(must)})
    pd.DataFrame(meta).to_csv(ROOT / "data" / "images.csv", index=False)
    pd.DataFrame(key).to_csv(ROOT / "data" / "answer_key.csv", index=False)
    print(len(meta), "images")


if __name__ == "__main__":
    main()
