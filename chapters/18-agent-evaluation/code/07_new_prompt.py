"""Somebody writes a friendlier prompt. The suite runs again, and says what it broke."""

import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from shop import TASKS, agent, new_world, state  # noqa: E402

FRIENDLY = """You help the customers of a bike shop, with your tools. Be friendly and
solve their problem right away. When you're done, tell them what you did."""
RUNS = Path(__file__).with_name("runs.jsonl")


def verdict(before, after, trials=5):
    """One run more or less is luck. Three less out of five isn't."""
    if after <= before - 3:
        return "BROKEN"
    return "fixed" if after >= before + 3 else ""


if __name__ == "__main__":
    before = Counter(run["task"] for run in map(
        json.loads, RUNS.read_text().splitlines()) if run["good"])
    print(f"{'':12} before   after")
    broken = []
    for name, (request, goal) in TASKS.items():
        after = 0
        for _ in range(5):
            db = new_world()
            agent(db, request, rules=FRIENDLY)
            after += state(db) == goal
        word = verdict(before[name], after)
        broken += [name] if word == "BROKEN" else []
        line = f"{name:12} {before[name]} of 5   {after} of 5   {word}"
        print(line.rstrip(), flush=True)
    print(f"\nthe new prompt {'must not go live' if broken else 'can go live'}")
