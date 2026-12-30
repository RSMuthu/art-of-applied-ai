"""Tickets in SQLite. Nothing in here knows about MCP."""

import sqlite3
import threading
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS tickets (
    number INTEGER PRIMARY KEY, title TEXT NOT NULL, status TEXT NOT NULL,
    team TEXT NOT NULL, text TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS history (
    number INTEGER NOT NULL, at TEXT DEFAULT CURRENT_TIMESTAMP,
    who TEXT NOT NULL, what TEXT NOT NULL);
"""


class NotFound(LookupError):
    """There's no such ticket. The message is for the model."""


class Store:
    def __init__(self, path):
        new = not Path(path).exists()
        self.lock = threading.Lock()  # each tool call runs in its own thread
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)
        if new:
            examples = Path(__file__).with_name("examples.sql").read_text()
            self.db.executescript(examples)

    def query(self, sql, values):
        with self.lock:
            return self.db.execute(sql, values).fetchall()

    def search(self, words, status, page, size=10):
        """Titles of the tickets that have every word, newest first, and how many."""
        where, values = "status = ?", [status]
        for word in words.split():
            where += " AND (title LIKE ? ESCAPE '\\' OR text LIKE ? ESCAPE '\\')"
            word = word.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            values += [f"%{word}%"] * 2
        [(count,)] = self.query(f"SELECT count(*) FROM tickets WHERE {where}", values)
        rows = self.query(f"SELECT number, title FROM tickets WHERE {where} "
                          "ORDER BY number DESC LIMIT ? OFFSET ?",
                          [*values, size, (page - 1) * size])
        return [f"{r['number']}: {r['title']}" for r in rows], count

    def read(self, number):
        found = self.query("SELECT * FROM tickets WHERE number = ?", (number,))
        if not found:
            raise NotFound(f"There's no ticket {number}. Use search_tickets first.")
        history = self.query("SELECT at, who, what FROM history WHERE number = ? "
                             "ORDER BY rowid", (number,))
        return dict(found[0]) | {"history": [f"{h['at']} {h['who']}: {h['what']}"
                                        for h in history]}

    def update(self, number, who, status=None, team=None):
        """Change a ticket, and write down who did it. Both or nothing."""
        self.read(number)
        changes = {k: v for k, v in (("status", status), ("team", team)) if v}
        with self.lock, self.db:
            for field, value in changes.items():  # the names come from the line above
                self.db.execute(f"UPDATE tickets SET {field} = ? WHERE number = ?",
                                (value, number))
                self.db.execute(
                    "INSERT INTO history (number, who, what) VALUES (?, ?, ?)",
                    (number, who, f"{field} is {value}"))
        return self.read(number)
