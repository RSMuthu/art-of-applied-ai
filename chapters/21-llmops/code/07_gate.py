"""A gate for each change: 40 tickets, but only ask what we don't know yet."""

import importlib
import json
import os
import sqlite3
import time
from pathlib import Path

import desk

versions = importlib.import_module("01_version")
CACHE = Path(os.getenv("GATE_CACHE", Path(__file__).with_name("gate-cache.db")))
MOST_CALLS = 200  # a gate that can cost any amount is a risk of its own
ALLOWED = 2  # so many tickets may get worse, then a person has to decide


def results(prompt, digest, tickets, ask, db, most=MOST_CALLS):
    """The label for each ticket, from the cache if this version has seen it."""
    version, calls, labels = versions.version(prompt, digest), 0, {}
    db.execute("CREATE TABLE IF NOT EXISTS seen "
               "(version, ticket, label, PRIMARY KEY (version, ticket))")
    for ticket in tickets:
        key = (version, ticket["id"])
        row = db.execute("SELECT label FROM seen WHERE version = ? AND ticket = ?",
                         key).fetchone()
        if not row:
            if calls == most:
                raise RuntimeError(f"more than {most} calls, stopped")
            calls += 1
            row = (json.dumps(ask(prompt, ticket["text"])),)
            with db:
                db.execute("INSERT INTO seen VALUES (?, ?, ?)", (*key, row[0]))
        labels[ticket["id"]] = json.loads(row[0])
    return labels, calls


def ask(prompt, text):
    reply = desk.litellm.completion(
        model=desk.MODEL, messages=desk.triage.render(prompt, text), max_tokens=60,
        temperature=prompt["temperature"], timeout=60)
    try:
        found = desk.triage.Labels.model_validate_json(
            desk.triage.last_json(reply.choices[0].message.content))
    except ValueError:
        return ["-", "-"]
    return [found.category, found.urgency]


def compare(tickets, old, new):
    """Which tickets did the change repair, and which did it break?"""
    good = {t["id"]: [t["category"], t["urgency"]] for t in tickets}
    was, now = ({i for i in good if labels[i] == good[i]} for labels in (old, new))
    return len(was), len(now), sorted(now - was), sorted(was - now)


if __name__ == "__main__":
    db, digest = sqlite3.connect(CACHE), versions.weights(desk.MODEL)
    v1, v2 = desk.triage.load_prompt("v1"), desk.triage.load_prompt("v2")
    v3 = v1 | {"system": v1["system"] + "\nIf you're not sure, say high."}
    for name, old, new in (("v2, the shorter prompt", v1, v2),
                           ("v2 again, nothing changed", v1, v2),
                           ("v3, one more sentence", v1, v3)):
        start = time.time()
        before, a = results(old, digest, desk.TICKETS, ask, db)
        after, b = results(new, digest, desk.TICKETS, ask, db)
        was, now, fixed, broken = compare(desk.TICKETS, before, after)
        print(f"{name}\n  {a + b} calls, {time.time() - start:.0f} s")
        print(f"  right: {was} before, {now} after. "
              f"{len(fixed)} repaired, {len(broken)} broken")
        print(f"  {'STOP: ' + ' '.join(broken) if len(broken) > ALLOWED else 'ok'}")
