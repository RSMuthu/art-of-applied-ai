"""uv run python -m triage_ops.gate v2: may this version go to customers?

It asks the model only for tickets that this version hasn't seen, and stops with exit
code 1 if the version breaks more tickets than allowed. The caller's cache is a file
that a build can keep.
"""

import argparse
import hashlib
import json
import os
import sqlite3
import sys

from triage import core
from triage.eval import DATA

from triage_ops import release


def fingerprint(version):
    """The prompt, the parameters and the model. `notes` and `owner` don't count."""
    prompt = core.load_prompt(version)
    parts = [prompt.get(k) for k in ("system", "examples", "temperature", "max_tokens")]
    model = os.getenv("TRIAGE_MODEL") or prompt["model"]
    parts += [model, os.getenv("MODEL_DIGEST", "")]
    return hashlib.sha256(json.dumps(parts).encode()).hexdigest()[:12]


def results(version, tickets, db, most):
    """The labels for each ticket, and how many calls that took."""
    db.execute("CREATE TABLE IF NOT EXISTS seen "
               "(version, ticket, label, PRIMARY KEY (version, ticket))")
    mark, labels, calls = fingerprint(version), {}, 0
    for ticket in tickets:
        text = hashlib.sha256(ticket["text"].encode()).hexdigest()
        row = db.execute("SELECT label FROM seen WHERE version = ? AND ticket = ?",
                         (mark, text)).fetchone()
        if not row:
            if calls == most:
                sys.exit(f"STOP: {version} needs more than {most} calls")
            calls += 1
            try:
                got = core.classify(ticket["text"], version)
                row = (f"{got.category} {got.urgency}",)
            except core.TriageError:
                row = ("no label",)
            with db:
                db.execute("INSERT INTO seen VALUES (?, ?, ?)", (mark, text, row[0]))
        labels[ticket["id"]] = row[0]
    return labels, calls


def check(new, old, tickets, db, allowed=2, most=200):
    right = {t["id"]: f"{t['category']} {t['urgency']}" for t in tickets}
    (before, a), (after, b) = (results(v, tickets, db, most) for v in (old, new))
    fixed = [i for i in right if after[i] == right[i] != before[i]]
    broken = [i for i in right if before[i] == right[i] != after[i]]
    return {"fixed": fixed, "broken": broken, "calls": a + b,
            "ok": len(broken) <= allowed}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("version")
    ap.add_argument("--cache", default="gate-cache.db")
    ap.add_argument("--allowed", type=int, default=2, help="tickets that may get worse")
    ap.add_argument("--most", type=int, default=200, help="calls for one version")
    args = ap.parse_args()
    tickets = [json.loads(line) for line in DATA.read_text().splitlines() if line]
    old = release.load()["stable"]
    found = check(args.version, old, tickets, sqlite3.connect(args.cache),
                  args.allowed, args.most)
    print(f"{args.version} against {old}: {len(found['fixed'])} repaired, "
          f"{len(found['broken'])} broken, {found['calls']} calls")
    print("ok" if found["ok"] else "STOP: " + " ".join(found["broken"]))
    sys.exit(not found["ok"])


if __name__ == "__main__":
    main()
