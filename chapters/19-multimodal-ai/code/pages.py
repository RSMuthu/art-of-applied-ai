"""Pages that we draw ourselves, so we know every word on them and where it is."""

import base64
import io
import os
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
import litellm  # noqa: E402

FONTS = Path(__file__).resolve().parents[3] / "assets" / "fonts"
EYES = os.getenv("COURSE_MODEL_VISION", "ollama_chat/qwen3-vl:4b")
SHOPS = ["Kestrel Parts", "Paper Works", "Harbour Cafe", "Blue Taxi", "Hotel Linde"]
THINGS = ["brake pads", "inner tube", "bike chain", "printer paper", "coffee",
          "saddle bag", "tyre lever", "bell", "front light", "soup of the day"]


class Page:
    """A white page. `words` keeps each text with its box: (text, x, y, x2, y2)."""

    def __init__(self, width, height, font="JetBrainsMono.ttf"):
        self.image = Image.new("RGB", (width, height), "white")
        self.pen, self.font, self.words = ImageDraw.Draw(self.image), font, []

    def write(self, x, y, text, size=24, right=False, color="black"):
        font = ImageFont.truetype(str(FONTS / self.font), size)
        for word in reversed(text.split()) if right else text.split():
            wide = font.getlength(word)
            x -= wide if right else 0
            self.pen.text((x, y), word, font=font, fill=color)
            self.words.append((word, x, y, x + wide, y + size * 1.3))
            x += -size * 0.6 if right else wide + size * 0.6


def receipt(seed, height=620):
    """A receipt, and what's on it."""
    dice, page = random.Random(seed), Page(560, height)
    rows = [(thing, dice.randint(2, 9), dice.randint(150, 4999) / 100)
            for thing in dice.sample(THINGS, 4)]
    shop, total = dice.choice(SHOPS), round(sum(n * price for _, n, price in rows), 2)
    page.write(40, 30, shop, 34)
    page.write(40, 80, f"Receipt no. {dice.randint(1000, 9999)}", 20)
    for i, (thing, n, price) in enumerate(rows):
        page.write(40, 150 + i * 60, f"{n} x {thing}", 22)
        page.write(520, 150 + i * 60, f"{n * price:.2f}", 22, right=True)
    page.pen.line((40, 400, 520, 400), fill="black", width=2)
    page.write(40, 420, "Total EUR", 28)
    page.write(520, 420, f"{total:.2f}", 28, right=True)
    page.write(40, 500, "Thank you and see you soon!", 18)
    return page, {"shop": shop, "total": total,
                  "lines": [round(n * price, 2) for _, n, price in rows]}


def screenshot():
    """What a colleague sends to the help desk, with more on it than they think."""
    page = Page(1120, 700)
    page.pen.rectangle((0, 0, 1120, 50), fill="#dddddd")
    page.write(20, 12, "Stock 4.2 - Kestrel Bikes", 22)
    page.write(1100, 12, "ines.moreau@kestrel.example", 18, right=True)
    page.pen.rectangle((180, 130, 940, 520), outline="black", width=3)
    page.write(220, 160, "The order could not be saved", 30)
    page.write(220, 230, "Error E-4117: the printer PR-08 is offline.", 22)
    page.write(220, 280, "Order 20931 waits in the queue since 09:42.", 22)
    page.write(220, 330, "Customer: Tom Baker, +353 21 555 0147", 22)
    page.pen.rectangle((700, 440, 900, 495), outline="black", width=2)
    page.write(745, 453, "Retry", 24)
    page.write(20, 660, "3 items open", 18)
    return page


def see(image, question, words=200, **more):
    """One picture, one question. The model thinks first, so it needs room for that."""
    file = io.BytesIO()
    image.save(file, "PNG")
    url = "data:image/png;base64," + base64.b64encode(file.getvalue()).decode()
    local = {"num_ctx": 8192} if EYES.startswith("ollama") else {}
    return litellm.completion(
        model=EYES, temperature=0, max_tokens=words + 1500, timeout=600,
        messages=[{"role": "user", "content": [
            {"type": "image_url", "image_url": {"url": url}},
            {"type": "text", "text": question}]}], **local, **more)


def look(image, question, words=200, **more):
    reply = see(image, question, words, **more)
    return (reply.choices[0].message.content or "").strip()
