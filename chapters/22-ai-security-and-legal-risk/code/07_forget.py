"""Dana wants to be forgotten. In how many places is she?"""

import json
import sqlite3
import sys
from importlib import import_module
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from office import CLIENTS  # noqa: E402

redact = import_module("06_redact")
STORES = ("prompts", "traces", "search_index", "exams")  # each one keeps a copy


def fill(db, text):
    """What happens to a letter in a normal AI app, without anybody deciding it."""
    for store in STORES:
        db.execute(f"CREATE TABLE {store} (body TEXT)")
        db.execute(f"INSERT INTO {store} VALUES (?)", (json.dumps({"input": text}),))
    db.execute("CREATE TABLE people (client TEXT, value TEXT, mark TEXT)")


def places(db, *values):
    """Every table that still has one of these values in it."""
    names = [row[0] for row in db.execute("SELECT name FROM sqlite_master")]
    return [name for name in names if any(
        value in str(row) for row in db.execute(f"SELECT * FROM {name}")
        for value in values)]


if __name__ == "__main__":
    dana = ("Dana Marsh", "41 872 330", "dana@marsh.example")

    plain = sqlite3.connect(":memory:")
    fill(plain, redact.LETTER)
    print("plain text, before:      ", places(plain, *dana))
    plain.execute("DELETE FROM prompts")  # the table that everybody thinks of
    print("the prompts are deleted: ", places(plain, *dana))

    marked = sqlite3.connect(":memory:")
    hidden, table = redact.hide(redact.LETTER, CLIENTS)
    fill(marked, hidden)
    marked.executemany("INSERT INTO people VALUES ('Dana Marsh', ?, ?)", table.items())
    print("with marks, before:      ", places(marked, *dana))
    marked.execute("DELETE FROM people WHERE client = 'Dana Marsh'")
    print("her rows are deleted:    ", places(marked, *dana))
    print("her son:                 ", places(marked, "Leo"))
