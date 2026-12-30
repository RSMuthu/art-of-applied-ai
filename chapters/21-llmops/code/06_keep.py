"""Keep the numbers for a year, and the words for a month."""

import json
import sqlite3
import time

DAY = 86_400
WORDS = ("ticket", "messages", "result")  # what a customer wrote, and what we answered


def open_store(path=":memory:"):
    db = sqlite3.connect(path)
    db.executescript("""
        CREATE TABLE IF NOT EXISTS numbers (
            id TEXT PRIMARY KEY, trace TEXT, customer TEXT, day REAL, facts TEXT);
        CREATE TABLE IF NOT EXISTS words (
            id TEXT PRIMARY KEY, customer TEXT, delete_after REAL, text TEXT);""")
    return db


def keep(db, span, customer, now, days=30):
    words = {k: span[k] for k in WORDS if k in span}
    facts = {k: v for k, v in span.items() if k not in WORDS}
    with db:
        db.execute("INSERT INTO numbers VALUES (?, ?, ?, ?, ?)",
                   (span["id"], span["trace"], customer, now, json.dumps(facts)))
        db.execute("INSERT INTO words VALUES (?, ?, ?, ?)",
                   (span["id"], customer, now + days * DAY, json.dumps(words)))


def clean(db, now):
    """Once a night."""
    with db:
        db.execute("DELETE FROM words WHERE delete_after <= ?", (now,))
        db.execute("DELETE FROM numbers WHERE day <= ?", (now - 365 * DAY,))


def forget(db, customer):
    """When a customer asks for it."""
    with db:
        db.execute("DELETE FROM words WHERE customer = ?", (customer,))
        db.execute("UPDATE numbers SET customer = NULL WHERE customer = ?",
                   (customer,))


if __name__ == "__main__":
    db, today = open_store(), time.time()
    answers = (("harbour-bakery", 400), ("harbour-bakery", 45), ("harbour-bakery", 3),
               ("bike-barn", 3))  # who, and how many days ago
    for n, (customer, age) in enumerate(answers):
        keep(db, {"id": f"s{n}", "trace": f"t{n}", "name": "write", "in": 100,
                  "out": 61, "ms": 1994, "ticket": "We were charged twice"}, customer,
             today - age * DAY)

    def show(when):
        count = [db.execute(f"SELECT count(*) FROM {t}").fetchone()[0]
                 for t in ("numbers", "words")]
        print(f"{when:32} {count[0]} with numbers, {count[1]} with words")

    show("four answers")
    clean(db, today)
    show("after the cleaning at night")
    forget(db, "harbour-bakery")
    show("the bakery wants to be forgotten")
