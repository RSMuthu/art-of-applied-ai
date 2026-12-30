"""Customers, tickets, and everything that anybody has done with them."""

import sqlite3
import threading
import time
from pathlib import Path

SCHEMA = """
CREATE TABLE accounts (id INTEGER PRIMARY KEY, name TEXT, email TEXT UNIQUE,
    plan TEXT, users INTEGER, status TEXT, owner TEXT);
CREATE TABLE charges (account INTEGER, day TEXT, dollars INTEGER, what TEXT);
CREATE TABLE incidents (day TEXT, status TEXT, what TEXT);
CREATE TABLE tickets (number INTEGER PRIMARY KEY, sender TEXT, text TEXT,
    status TEXT DEFAULT 'new', category TEXT, urgency TEXT, draft TEXT, source TEXT,
    why TEXT DEFAULT '', answer TEXT, came REAL, done REAL);
CREATE TABLE history (number INTEGER, at REAL, who TEXT, what TEXT);
"""


class Store:
    def __init__(self, path=":memory:"):
        new = path == ":memory:" or not Path(path).exists()
        self.lock = threading.Lock()  # FastAPI and MCP call us from several threads
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        if new:
            examples = Path(__file__).with_name("examples.sql").read_text()
            self.db.executescript(SCHEMA + examples)

    def rows(self, sql, *values):
        with self.lock, self.db:
            return [dict(row) for row in self.db.execute(sql, values)]

    def add(self, sender, text):
        [row] = self.rows("INSERT INTO tickets (sender, text, came) VALUES (?, ?, ?) "
                          "RETURNING number", sender.strip().lower(), text, time.time())
        self.note(row["number"], sender, "wrote to us")
        return row["number"]

    def ticket(self, number):
        found = self.rows("SELECT * FROM tickets WHERE number = ?", number)
        if not found:
            raise LookupError(f"There's no ticket {number}.")
        return found[0]

    def change(self, number, who, what, **fields):
        """The names of the fields come from our code, never from outside."""
        names = ", ".join(f"{name} = ?" for name in fields)
        self.rows(f"UPDATE tickets SET {names} WHERE number = ?",
                  *fields.values(), number)
        self.note(number, who, what)

    def note(self, number, who, what):
        self.rows("INSERT INTO history VALUES (?, ?, ?, ?)",
                  number, time.time(), who, what)

    @staticmethod
    def now():
        return time.time()

    def account(self, number):
        """The account of the person who wrote the ticket, and of nobody else."""
        found = self.rows("SELECT accounts.* FROM accounts JOIN tickets "
                          "ON email = sender WHERE number = ?", number)
        return found[0] if found else None

    def others(self, number):
        """Other customers whose names are in the ticket."""
        return [row["name"] for row in self.rows(
            "SELECT name FROM accounts, tickets WHERE number = ? AND email <> sender "
            "AND instr(lower(text), lower(name))", number)]
