"""A price list with three columns. The same words, once flat and once as a table."""

import os

from pages import Page, litellm

MODEL = os.getenv("COURSE_MODEL", "ollama_chat/llama3.1:8b")
ROWS = [("Service", "Members", "Guests"), ("Small check", "39", "55"),
        ("Large check", "89", "120"), ("New chain", "", "28"),
        ("Bleed brakes", "31", "44"), ("True a wheel", "", "25"),
        ("Wash", "12", ""), ("Fit a child seat", "", "19")]
QUESTIONS = [("What does a guest pay for a large check?", "120"),
             ("What does a member pay for bleeding the brakes?", "31"),
             ("Does the list have a price for members for a new chain?", "no"),
             ("What does a guest pay for a new chain?", "28"),
             ("Does the list have a price for guests for a wash?", "no"),
             ("What does a guest pay for truing a wheel?", "25"),
             ("What does a member pay for a wash?", "12"),
             ("Does the list have a price for members for a child seat?", "no")]


def price_list():
    page = Page(900, 560)
    for i, row in enumerate(ROWS):
        for x, text in zip((40, 480, 700), row):
            page.write(x, 40 + i * 60, text, 24)
    return page


def flat(words):
    """What simple text recognition gives you: all words, from the top to the end."""
    return " ".join(w[0] for w in words)


def table(words, columns=(0, 460, 680)):
    """Words with the same height are a row, and their left edge finds the column."""
    rows = {}
    for text, x, y, *_ in words:
        row = rows.setdefault(round(y / 20), [""] * len(columns))
        place = sum(x >= left for left in columns) - 1
        row[place] = f"{row[place]} {text}".strip()
    lines = [" | ".join(cell or "-" for cell in rows[y]) for y in sorted(rows)]
    return "\n".join(f"| {line} |" for line in lines)


def ask(text, question):
    local = {"num_ctx": 8192} if MODEL.startswith("ollama") else {}
    reply = litellm.completion(model=MODEL, temperature=0, max_tokens=20, timeout=300,
                               **local, messages=[{"role": "user", "content":
                               f"Our price list in euros:\n{text}\n\n{question} Reply "
                               "with the number only, or with yes or no."}])
    return reply.choices[0].message.content.strip().lower().rstrip(".")


if __name__ == "__main__":
    words = price_list().words
    print(flat(words), table(words), sep="\n\n", end="\n\n")
    good = {flat: 0, table: 0}
    for question, right in QUESTIONS:
        said = {way: ask(way(words), question) for way in good}
        for way in good:
            good[way] += said[way] == right
        print(f"{question:58} {right:>4}   flat: {said[flat]:4} table: {said[table]}")
    print(f"\nflat {good[flat]} of {len(QUESTIONS)}, "
          f"as a table {good[table]} of {len(QUESTIONS)}")
