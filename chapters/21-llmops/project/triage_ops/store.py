"""What we answered, what a colleague corrected, and the words for a month."""

import secrets
import sqlite3
import threading
import time

DAY = 86_400


class Store:
    def __init__(self, path=":memory:", days=30):
        self.days, self.lock = days, threading.Lock()
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS answers (
                id TEXT PRIMARY KEY, at REAL, customer TEXT, version TEXT, who TEXT,
                category TEXT, urgency TEXT, tokens_in INT, tokens_out INT, ms INT,
                right_category TEXT, right_urgency TEXT);
            CREATE TABLE IF NOT EXISTS words (
                id TEXT PRIMARY KEY, delete_after REAL, text TEXT);""")

    def run(self, sql, *values):
        with self.lock, self.db:
            return self.db.execute(sql, values).fetchall()

    def add(self, customer, text, answer, now=None):
        now, name = now or time.time(), secrets.token_hex(8)
        facts = (answer[k] for k in ("version", "who", "category", "urgency",
                                     "tokens_in", "tokens_out", "ms"))
        self.run("INSERT INTO answers VALUES (?,?,?,?,?,?,?,?,?,?,NULL,NULL)",
                 name, now, customer, *facts)
        self.run("INSERT INTO words VALUES (?,?,?)", name, now + self.days * DAY, text)
        return name

    def correct(self, name, category, urgency):
        """A colleague moved the ticket. That's the best feedback there is."""
        return bool(self.run("UPDATE answers SET right_category = ?, right_urgency = ? "
                             "WHERE id = ? RETURNING id", category, urgency, name))

    def versions(self, since=0):
        """For each version: how many answers, and how many somebody corrected."""
        return {version: (n, wrong) for version, n, wrong in self.run(
            "SELECT version, count(*), sum(right_category IS NOT NULL AND "
            "(right_category != category OR right_urgency != urgency)) "
            "FROM answers WHERE at >= ? AND who = 'model' GROUP BY version", since)}

    def tokens(self, since=0):
        """For each customer: tokens in and out."""
        return {customer: (a, b) for customer, a, b in self.run(
            "SELECT customer, sum(tokens_in), sum(tokens_out) FROM answers "
            "WHERE at >= ? GROUP BY customer ORDER BY 2 DESC", since)}

    def lessons(self):
        """Corrected tickets, for a person to read before they join the eval set."""
        return self.run("SELECT text, right_category, right_urgency FROM answers "
                        "JOIN words USING (id) WHERE right_category IS NOT NULL")

    def clean(self, now=None):
        self.run("DELETE FROM words WHERE delete_after <= ?", now or time.time())
