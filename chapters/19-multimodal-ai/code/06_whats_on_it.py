"""A screenshot shows more than its sender thinks. Cover it before it leaves."""

import re
from itertools import accumulate

from PIL import Image, ImageDraw
from pages import look, screenshot

RULES = {"mail address": r"\S+@\S+\.\w+", "phone number": r"\+?\d[\d ]{7,}\d",
         "customer": r"(?<=Customer: )\w+ \w+"}
QUESTIONS = ["Which mail address is on it?", "Which phone number is on it?",
             "What is the name of the customer?", "What is the error code?"]


def lines(words):
    """Words with the same height are one line. Real pages need text recognition."""
    rows = {}
    for word in words:
        rows.setdefault(round(word[2] / 5), []).append(word)
    return [sorted(row, key=lambda w: w[1]) for row in rows.values()]


def cover(image, words):
    """Black boxes over everything that a rule finds. The original stays as it is."""
    image, found = image.copy(), []
    pen = ImageDraw.Draw(image)
    for row in lines(words):
        text = " ".join(word[0] for word in row)
        at = [0, *accumulate(len(word[0]) + 1 for word in row)]  # where words begin
        for name, rule in RULES.items():
            for hit in re.finditer(rule, text):
                found.append(name)
                hide = [word for word, start in zip(row, at)
                        if start < hit.end() and start + len(word[0]) > hit.start()]
                pen.rectangle((*hide[0][1:3], *hide[-1][3:]), fill="black")
    return image, found


if __name__ == "__main__":
    page = screenshot()
    covered, found = cover(page.image, page.words)
    print("covered:", ", ".join(found), end="\n\n")
    for question in QUESTIONS:
        print(question)
        for name, picture in (("before", page.image), ("after", covered)):
            reply = look(picture, f"{question} Reply with that only. If you can't read "
                         "it, reply with: not readable.", 30)
            print(f"  {name:7} {reply}")
    photo = Image.new("RGB", (100, 100))
    data = photo.getexif()
    data[0x010F], data[0x0132] = "Phone 12", "2026:12:23 09:42:00"
    photo.info["exif"] = data.tobytes()
    clean = Image.frombytes(photo.mode, photo.size, photo.tobytes())
    print(f"\nin the file of a photo: {list(data.values())}")
    print(f"after we copied only the pixels: {list(clean.getexif().values())}")
