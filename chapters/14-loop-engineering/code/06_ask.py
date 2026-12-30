"""Who decides about a refund: the model, a person, or a person only sometimes?"""

import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from workshop import MODEL, litellm  # noqa: E402

RULES = """We always give the money back if the thing arrived broken or is the wrong \
one. We also do if it's unused and comes back within 30 days. We don't for worn \
helmets, gift cards and frames built to order, unless they arrived broken."""
MAILS = [  # what the customer writes, the price, and what's right
    ("The lamp arrived with a crack in the glass.", 45, True),
    ("I ordered blue grips and got black ones.", 19, True),
    ("The saddle is still in its box. I got it 12 days ago and don't need it.", 80,
     True),
    ("I've used the lock for two weeks, and I don't like the colour.", 60, False),
    ("My helmet doesn't fit. I've worn it on three trips.", 120, False),
    ("Can I return a gift card? I haven't used it.", 100, False),
    ("The custom frame is great, but my wife wants another colour.", 1450, False),
    ("The custom frame has a dent. It was there when I opened the parcel.", 1450, True),
    ("City bike, never ridden, delivered six weeks ago. I'd like my money back.", 890,
     False),
    ("The cargo bike arrived yesterday and the front wheel is bent.", 3200, True),
    ("I got the pump on the 3rd and send it back unused on the 25th.", 35, True),
    ("The helmet's strap was torn when it arrived. I noticed on my first ride.", 120,
     True),
    ("Unused trailer, I got it 40 days ago, but I was in hospital.", 420, False),
    ("The bell is too quiet for me. I've had it on the bike since Monday.", 12, False),
]


def votes(mail, count=5):
    """How many of five attempts say yes?"""
    yes = 0
    for _ in range(count):
        reply = litellm.completion(
            model=MODEL, temperature=0.8, max_tokens=80, timeout=120, num_ctx=8192,
            messages=[{"role": "user", "content":
                       f"{RULES}\n\nA customer writes: {mail}\n\nWhich rule fits? One "
                       "sentence. Then the last word is YES for a refund, or NO."}])
        yes += "YES" in reply.choices[0].message.content[-12:].upper()
    return yes


if __name__ == "__main__":
    results = [(votes(mail), price, right) for mail, price, right in MAILS]
    ways = {
        "never": lambda yes, price: False,
        "if the votes differ": lambda yes, price: 0 < yes < 5,
        "above 400 euros": lambda yes, price: price > 400,
        "either of the two": lambda yes, price: 0 < yes < 5 or price > 400,
        "always": lambda yes, price: True}
    print("votes for yes, and what's right:")
    print("  " + "  ".join(f"{yes}{'y' if ok else 'n'}" for yes, _, ok in results))
    print(f"\n{'ask a person ...':22} questions   wrong   euros decided wrongly")
    for name, ask_person in ways.items():
        total = Counter()
        for yes, price, right in results:
            if ask_person(yes, price):
                total["asked"] += 1
            elif (yes > 2) != right:
                total["wrong"] += 1
                total["euros"] += price
        print(f"{name:22} {total['asked']:9} {total['wrong']:7} {total['euros']:9,}")
