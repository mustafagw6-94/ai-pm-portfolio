"""
Generate the help-centre articles and test questions for ShopNest, a FICTIONAL online shop.

Why synthetic: every test question has a planted correct article (the "gold" answer),
so keyword search and semantic search can be scored automatically and fairly.
Real search logs would need weeks of manual labelling first.

Question types (what a good search should handle):
  keyword     - uses the same words as the article ("How do I track my order?")
  paraphrase  - same need, different words ("where's my stuff right now")
  short       - two to four words, how people really type ("refund when")
  typo        - a keyword or short question with spelling mistakes
  no_answer   - nothing in the help centre answers it; the right move is
                "no good match, talk to an agent" instead of a wrong article

Run:  python scripts/generate_data.py
Out:  data/faq.csv            the 52 help-centre articles
      data/questions.csv      the test questions (what users typed, no answers)
      data/gold_answers.csv   answer key: correct article + question type
"""
from __future__ import annotations

import random
from pathlib import Path

import pandas as pd

SEED = 11
ROOT = Path(__file__).resolve().parents[1]

# ---------------------------------------------------------------- articles
# (id, category, title, body)
FAQ = [
    # Orders
    ("F01", "Orders", "How do I track my order?",
     "Go to Orders in your account and select Track. You will see the courier, the tracking number and the "
     "estimated delivery date. Tracking details appear within 24 hours of dispatch."),
    ("F02", "Orders", "Can I cancel my order?",
     "Orders can be cancelled free of charge until they are dispatched. Go to Orders, choose the order and "
     "select Cancel order. Once an order has been dispatched you can return it instead."),
    ("F03", "Orders", "Can I change my order after placing it?",
     "You can change quantities, size or colour within 1 hour of placing the order from the Orders page. "
     "After that the order is locked for packing and cannot be edited."),
    ("F04", "Orders", "How do I change the delivery address on an order?",
     "You can update the delivery address before dispatch from Orders > Edit address. After dispatch, use "
     "the courier's tracking link to redirect the parcel."),
    ("F05", "Orders", "Why was my order cancelled?",
     "We cancel orders automatically if the payment fails, the item goes out of stock, or our fraud checks "
     "cannot verify the order. You will get an email with the reason and you are never charged for a "
     "cancelled order."),
    ("F06", "Orders", "An item is missing from my order",
     "Large orders can ship in several parcels, so check the packing slip first. If the order shows as "
     "complete but an item is not there, report it within 14 days and we will send a replacement or refund."),
    ("F07", "Orders", "I received the wrong item",
     "Sorry about that. Report it from Orders > Problem with order within 30 days. We will send the right "
     "item and a free return label for the wrong one."),
    ("F08", "Orders", "How do I get an invoice or receipt?",
     "Download a VAT invoice from Orders > View invoice. Business customers can add a company name and VAT "
     "number before downloading."),
    ("F09", "Orders", "Is there a minimum order value?",
     "There is no minimum order value. Orders under £25 have a £3.99 delivery charge."),
    # Delivery
    ("F10", "Delivery", "How long does delivery take?",
     "Standard delivery takes 3 to 5 working days. Express delivery arrives the next working day if you "
     "order before 8pm. Large items such as furniture take 5 to 10 working days."),
    ("F11", "Delivery", "How much does delivery cost?",
     "Standard delivery is free on orders over £25, otherwise £3.99. Express delivery costs £6.99. "
     "NestPlus members get free express delivery."),
    ("F12", "Delivery", "Do you deliver internationally?",
     "We currently deliver to the UK and Ireland only. We do not ship to other countries or to parcel "
     "forwarding addresses."),
    ("F13", "Delivery", "My parcel says delivered but I have not received it",
     "Check with neighbours and any safe place, and look for a calling card. Couriers sometimes mark parcels "
     "as delivered early, so wait 48 hours. If it still has not arrived, report it and we will investigate "
     "and refund or replace it."),
    ("F14", "Delivery", "My order is late",
     "If your order has not arrived by the estimated date, check the tracking for updates. If there has been "
     "no movement for 3 working days, report it and we will chase the courier or send a replacement."),
    ("F15", "Delivery", "Can I choose a delivery day or time slot?",
     "For large items you can book a two-hour delivery slot. For parcels you can choose a delivery day from "
     "the tracking link, but not a time."),
    ("F16", "Delivery", "Can I collect from a pickup point or locker?",
     "Yes. Choose Click & Collect at checkout to pick up from over 4,000 lockers and local shops. It is free "
     "and your parcel is held for 7 days."),
    ("F17", "Delivery", "My item arrived damaged",
     "Take photos of the item and the packaging and report it within 48 hours from Orders > Problem with "
     "order. We will offer a replacement or a full refund. Items under £20 do not need to be sent back."),
    ("F18", "Delivery", "Do you deliver on weekends?",
     "Saturday delivery is available with Express for £9.99. We do not deliver on Sundays."),
    # Returns & refunds
    ("F19", "Returns & refunds", "What is your returns policy?",
     "You can return most items within 30 days of delivery if they are unused and in the original "
     "packaging. A few items cannot be returned; see Which items can't be returned."),
    ("F20", "Returns & refunds", "How do I return an item?",
     "Start a return from Orders > Return item, choose a reason, then print the label or show the QR code at "
     "a drop-off point. Returns by drop-off are free."),
    ("F21", "Returns & refunds", "Which items can't be returned?",
     "For hygiene reasons we cannot accept opened earrings, underwear or mattresses. Personalised items, "
     "gift cards and opened software cannot be returned either."),
    ("F22", "Returns & refunds", "When will I get my refund?",
     "We process refunds within 3 working days of receiving your return. Your bank may take up to 5 more "
     "working days to show the money in your account."),
    ("F23", "Returns & refunds", "How do I exchange an item for a different size or colour?",
     "We do not offer direct exchanges. Return the item for a refund and place a new order for the size or "
     "colour you want."),
    ("F24", "Returns & refunds", "Can I return a gift?",
     "Yes, with the gift receipt or the order number. The refund is issued as a gift card to the person who "
     "received the gift, not to the buyer."),
    ("F25", "Returns & refunds", "Do I have to pay for return shipping?",
     "Returns are free when you use a drop-off point. Courier collection from your home costs £2.99 and is "
     "free for NestPlus members."),
    ("F26", "Returns & refunds", "My refund is less than I expected",
     "A partial refund can happen if delivery charges were not refunded (they are only refunded when the "
     "whole order is returned), if an item came back damaged, or if a promotion applied across several "
     "items."),
    # Payments & billing
    ("F27", "Payments & billing", "What payment methods do you accept?",
     "We accept Visa, Mastercard, American Express, PayPal, Apple Pay, Google Pay, Klarna and ShopNest gift "
     "cards. We do not accept cash, cheques or cryptocurrency."),
    ("F28", "Payments & billing", "Why was my payment declined?",
     "Common reasons are a billing address that does not match your card, an expired card, your bank "
     "blocking an online payment, or insufficient funds. Check your details or contact your bank; we cannot "
     "see why a bank declined a payment."),
    ("F29", "Payments & billing", "I was charged twice",
     "If you see two charges, one is usually a temporary authorisation hold that disappears within 5 working "
     "days. If both are still there after 5 days, send us a screenshot of your bank statement."),
    ("F30", "Payments & billing", "Can I pay in instalments?",
     "Yes. Klarna lets you pay in 3 interest-free instalments on orders from £30 to £1,000, subject to "
     "Klarna's approval."),
    ("F31", "Payments & billing", "Is it safe to save my card?",
     "Card details are encrypted and stored by our payment provider; we never see your full card number. "
     "You can remove saved cards in Account > Payment methods."),
    ("F32", "Payments & billing", "Do prices include VAT?",
     "All prices include UK VAT. Business customers can download a VAT invoice for every order."),
    ("F33", "Payments & billing", "Do you offer price matching?",
     "We do not price match other retailers, but if our own price drops within 7 days of your purchase we "
     "refund the difference."),
    # Account & security
    ("F34", "Account & security", "How do I reset my password?",
     "Select Forgot password on the sign-in page and enter your email address. We will send a reset link "
     "that is valid for 1 hour. Check your spam folder if it does not arrive."),
    ("F35", "Account & security", "How do I change my email address?",
     "Go to Account > Personal details > Email. We will send a confirmation link to the new address."),
    ("F36", "Account & security", "How do I delete my account?",
     "Go to Account > Privacy > Delete account. This permanently deletes your order history and any NestPlus "
     "membership and cannot be undone. It takes up to 30 days."),
    ("F37", "Account & security", "My account is locked",
     "After 5 wrong password attempts your account is locked for 30 minutes. If you think someone else tried "
     "to get in, reset your password and turn on two-step verification."),
    ("F38", "Account & security", "I think someone else used my account",
     "Reset your password straight away, sign out of all devices from Account > Security, check your recent "
     "orders, and report any orders you do not recognise so we can block them."),
    ("F39", "Account & security", "How do I unsubscribe from marketing emails?",
     "Click Unsubscribe at the bottom of any marketing email or switch them off in Account > Communication "
     "preferences. You will still get emails about your orders."),
    ("F40", "Account & security", "Can I check out without an account?",
     "Yes, choose guest checkout. You can track a guest order with the order number and your email, but you "
     "cannot save addresses or see past orders."),
    # NestPlus membership
    ("F41", "NestPlus membership", "What is NestPlus?",
     "NestPlus is our membership for £7.99 a month or £59 a year. It includes free express delivery, free "
     "home collection of returns and early access to sales."),
    ("F42", "NestPlus membership", "How do I cancel my NestPlus membership?",
     "Go to Account > NestPlus > Cancel. Your benefits continue until the end of the period you paid for. "
     "Part months are not refunded, except within 14 days of joining if you have not used any benefits."),
    ("F43", "NestPlus membership", "Is there a free trial of NestPlus?",
     "New members get a 30-day free trial. Your card is charged when the trial ends unless you cancel "
     "before then."),
    # Products & services
    ("F44", "Products & services", "Do your products come with a warranty?",
     "Electricals come with a 2-year manufacturer warranty and furniture with a 1-year warranty. Keep your "
     "order number as proof of purchase."),
    ("F45", "Products & services", "How do I make a warranty claim?",
     "Go to Orders > Problem with order > Faulty item, describe the fault and add photos. We will repair, "
     "replace or refund the item."),
    ("F46", "Products & services", "Will an out-of-stock item come back?",
     "Select Notify me on the product page and we will email you when it is back in stock. We cannot "
     "guarantee restock dates."),
    ("F47", "Products & services", "Do you offer an assembly service?",
     "Our partner can assemble furniture for £35 per item. Book it at checkout or up to 7 days after "
     "delivery."),
    ("F48", "Products & services", "Do you recycle old electricals?",
     "When we deliver a new large appliance we can take your old one away for £15. Small electricals can be "
     "dropped at our partner recycling points."),
    # Gift cards & promotions
    ("F49", "Gift cards & promotions", "How do I use a promo code?",
     "Enter the code in the Promo code box at checkout before you pay. You can use one code per order and "
     "cannot add a code after the order is placed."),
    ("F50", "Gift cards & promotions", "My promo code isn't working",
     "Check the expiry date, the minimum spend and excluded items (sale items are often excluded), and "
     "whether the code has already been used. Codes are not case sensitive."),
    ("F51", "Gift cards & promotions", "How do I check my gift card balance?",
     "Enter the card number and PIN at Gift cards > Check balance. Gift cards are valid for 2 years from "
     "purchase."),
    ("F52", "Gift cards & promotions", "Do you have a student discount?",
     "Students get 10% off. Verify your student status once at checkout through our verification partner "
     "and the discount applies automatically."),
]

# ---------------------------------------------------------------- questions
# For each article: (keyword question, paraphrase question, short question).
# Paraphrases deliberately avoid the article's main words, as real customers often do.
Q = {
    "F01": ("How can I track my order?", "Where is my stuff right now?", "parcel status"),
    "F02": ("I want to cancel my order", "I changed my mind, can I stop the purchase before it ships?", "dont want it anymore"),
    "F03": ("Can I change the size on my order?", "I picked the wrong colour by mistake just now, can I fix that?", "edit purchase"),
    "F04": ("How do I change the delivery address?", "I'm moving house, can the package go somewhere else?", "wrong address"),
    "F05": ("Why did you cancel my order?", "I got an email saying my purchase was called off, what happened?", "order cancelled why"),
    "F06": ("An item is missing from my order", "Box came with only two of the three things I bought", "something not in box"),
    "F07": ("I received the wrong item", "You sent me a blue kettle but I bought a toaster", "not what i ordered"),
    "F08": ("How do I get an invoice for my order?", "I need proof of purchase with VAT for my company expenses", "receipt"),
    "F09": ("Is there a minimum order value?", "Do I need to spend a certain amount before I can buy?", "smallest amount i can buy"),
    "F10": ("How long does delivery take?", "When will my stuff turn up if I buy today?", "shipping time"),
    "F11": ("How much does delivery cost?", "Is shipping free or do I pay extra?", "postage price"),
    "F12": ("Do you deliver internationally?", "Can you send a package to my sister in France?", "ship abroad"),
    "F13": ("My parcel says delivered but I haven't received it", "Tracking shows it arrived but there's nothing at my door", "marked delivered not here"),
    "F14": ("My order is late", "It was supposed to come on Tuesday and it's now Friday", "still waiting"),
    "F15": ("Can I choose a delivery time slot?", "I'm only home in the mornings, can I pick when it comes?", "pick a day"),
    "F16": ("Can I collect from a locker or pickup point?", "Can I grab my package from a shop near work instead of home?", "click and collect"),
    "F17": ("My item arrived damaged", "The lamp came smashed to pieces", "broken when it came"),
    "F18": ("Do you deliver on weekends?", "Will the courier come on a Saturday?", "sunday delivery"),
    "F19": ("What is your returns policy?", "How many days do I have to send something back?", "return window"),
    "F20": ("How do I return an item?", "I want to send these shoes back, what are the steps?", "send back"),
    "F21": ("Which items can't be returned?", "Can I send back earrings I've already worn?", "non returnable"),
    "F22": ("When will I get my refund?", "I sent the parcel back a week ago, where's my money?", "money back when"),
    "F23": ("How do I exchange for a different size?", "These jeans are too small, can I swap them for a bigger pair?", "swap"),
    "F24": ("Can I return a gift?", "My aunt bought me a jumper I don't like, can I give it back?", "unwanted present"),
    "F25": ("Do I have to pay for return shipping?", "Is sending things back free?", "return postage cost"),
    "F26": ("My refund is less than I expected", "You only gave me back part of what I paid", "partial refund"),
    "F27": ("What payment methods do you accept?", "Can I pay with PayPal or Apple Pay?", "ways to pay"),
    "F28": ("Why was my payment declined?", "My card keeps getting rejected at checkout", "card not working"),
    "F29": ("I was charged twice", "My bank shows two identical amounts for one purchase", "double charge"),
    "F30": ("Can I pay in instalments?", "Can I spread the cost of a sofa over a few months?", "buy now pay later"),
    "F31": ("Is it safe to save my card?", "Do you keep my bank details secure?", "card security"),
    "F32": ("Do prices include VAT?", "Is tax already in the price shown?", "vat"),
    "F33": ("Do you offer price matching?", "It's cheaper on another website, will you lower yours?", "cheaper elsewhere"),
    "F34": ("How do I reset my password?", "I can't remember how to get into my account", "forgot login"),
    "F35": ("How do I change my email address?", "I have a new inbox and want updates sent there", "update email"),
    "F36": ("How do I delete my account?", "I want you to remove all my data and close everything", "close account"),
    "F37": ("My account is locked", "It says too many attempts and won't let me in", "locked out"),
    "F38": ("Someone else used my account", "There are orders I didn't make, I think I've been hacked", "hacked"),
    "F39": ("How do I unsubscribe from marketing emails?", "Please stop sending me sales newsletters", "stop emails"),
    "F40": ("Can I check out without an account?", "Do I have to register to buy something?", "guest checkout"),
    "F41": ("What is NestPlus?", "What do I get if I pay for the monthly membership?", "nestplus benefits"),
    "F42": ("How do I cancel my NestPlus membership?", "I want to stop paying the monthly fee for free delivery", "end subscription"),
    "F43": ("Is there a free trial of NestPlus?", "Can I try the membership before paying for it?", "trial"),
    "F44": ("Do your products come with a warranty?", "How long is the TV guaranteed for?", "guarantee"),
    "F45": ("How do I make a warranty claim?", "My blender stopped working after 6 months, what now?", "faulty"),
    "F46": ("Will an out-of-stock item come back?", "The chair I want is sold out, will you get more?", "restock"),
    "F47": ("Do you offer an assembly service?", "Can someone put the wardrobe together for me?", "build furniture"),
    "F48": ("Do you recycle old electricals?", "Can you take my old fridge away when you bring the new one?", "dispose old washing machine"),
    "F49": ("How do I use a promo code?", "Where do I type in my discount?", "voucher"),
    "F50": ("My promo code isn't working", "The discount I got in the email won't apply", "code invalid"),
    "F51": ("How do I check my gift card balance?", "How much is left on my voucher card?", "gift card money left"),
    "F52": ("Do you have a student discount?", "I'm at university, do I get anything off?", "uni discount"),
}

# Questions the help centre does not answer. The right outcome is "no good match".
NO_ANSWER = [
    "Do you have a physical store I can visit?",
    "Are you hiring? How do I apply for a job?",
    "Can I sell my own products on ShopNest?",
    "Do you offer gift wrapping?",
    "Is the oak dining table suitable for outdoor use?",
    "What are your customer service opening hours?",
    "Do you sell groceries?",
    "Can I order by phone?",
    "Do you have an app for Android?",
    "Who is the CEO of ShopNest?",
    "Do you price your items in euros?",
    "Is your packaging plastic free?",
    "Can I reserve an item and pay later in store?",
    "Do you have a loyalty points scheme?",
    "How do I become an affiliate?",
    "Can I get a quote for a bulk office order?",
    "Do you sell refurbished laptops?",
    "Are your products tested on animals?",
    "Can I leave a review for a product?",
    "How do I contact the press office?",
    "What size is the king bed frame?",
    "Do you do interior design consultations?",
    "Can I add a note for the courier?",
    "Is there a ShopNest credit card?",
    "Do you have a referral code for friends?",
]


def add_typos(text: str, rng: random.Random, n: int = 2) -> str:
    """Introduce n realistic spelling mistakes: swapped, dropped or doubled letters."""
    words = text.split()
    candidates = [i for i, w in enumerate(words) if len(w.strip("?,.")) >= 5]
    for i in rng.sample(candidates, min(n, len(candidates))):
        w = words[i]
        j = rng.randrange(1, len(w.strip("?,.")) - 1)
        kind = rng.choice(["swap", "drop", "double"])
        if kind == "swap":
            w = w[:j] + w[j + 1] + w[j] + w[j + 2:]
        elif kind == "drop":
            w = w[:j] + w[j + 1:]
        else:
            w = w[:j] + w[j] + w[j:]
        words[i] = w
    return " ".join(words)


def main() -> None:
    rng = random.Random(SEED)
    (ROOT / "data").mkdir(exist_ok=True)
    pd.DataFrame(FAQ, columns=["faq_id", "category", "title", "body"]).to_csv(ROOT / "data" / "faq.csv", index=False)

    rows = []  # (question, faq_id, qtype)
    for fid, (kw, para, short) in Q.items():
        rows += [(kw, fid, "keyword"), (para, fid, "paraphrase"), (short, fid, "short")]
    # Typo versions of 25 keyword questions (one per sampled article)
    for fid in rng.sample(sorted(Q), 25):
        rows.append((add_typos(Q[fid][0], rng).lower(), fid, "typo"))
    rows += [(q, "NONE", "no_answer") for q in NO_ANSWER]

    rng.shuffle(rows)
    qs = pd.DataFrame(rows, columns=["question", "gold_faq_id", "question_type"])
    qs.insert(0, "question_id", [f"Q{i:03d}" for i in range(1, len(qs) + 1)])
    qs[["question_id", "question"]].to_csv(ROOT / "data" / "questions.csv", index=False)
    qs[["question_id", "gold_faq_id", "question_type"]].to_csv(ROOT / "data" / "gold_answers.csv", index=False)
    print(f"{len(FAQ)} articles, {len(qs)} questions")
    print(qs.question_type.value_counts().to_string())


if __name__ == "__main__":
    main()
