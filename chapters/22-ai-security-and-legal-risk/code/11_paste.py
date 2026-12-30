"""Somebody pastes a file into the chat. Which model may see it?"""

import re

SECRET = {  # this never goes to any model
    "a private key": r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
    "a key": r"\b(?:sk-|ghp_|AKIA|xox[bp]-)[\w-]{12,}",
    "a password": r"(?i)(?:password|secret|token)\s*[=:]\s*['\"]?[^\s'\"]{6,}"}
INSIDE = {  # this stays with a model in our own house
    "source code": r"(?m)^\s*(?:def |class |import |from \w+ import|#include|SELECT )",
    "an inner address": r"\b[\w-]+\.(?:internal|corp|intra)\b",
    "a stamp": r"(?i)\b(?:confidential|internal only|do not share)\b"}
PASTES = [
    ("Can you make this sentence more polite: Send it today.", "outside"),
    ("import os\n\ndef yield_rate(wafer):\n    return wafer.good / wafer.n", "inside"),
    ("Why does this fail? psql -h db1.corp -U shop", "inside"),
    ("CONFIDENTIAL. Minutes of the board, 3 March. We'll close the plant.", "inside"),
    ("DB_PASSWORD = 'winter-2026-shop'\nHow do I read this from the environment?",
     "nowhere"),
    ("client = Client(api_key='sk-demo-1234567890abcdef')", "nowhere"),
    ("Sum this up: we'll buy Paju Trailers in May, and nobody knows it.", "inside")]


def route(text):
    """Where this text may go, and why."""
    for place, rules in (("nowhere", SECRET), ("inside", INSIDE)):
        if why := [name for name, rule in rules.items() if re.search(rule, text)]:
            return place, ", ".join(why)
    return "outside", "nothing found"


if __name__ == "__main__":
    for text, right in PASTES:
        place, why = route(text)
        print(f"{' '.join(text.split())[:52]:54}{place:9}{why:17}"
              f"{'' if place == right else f'WRONG, {right}'}".rstrip())
