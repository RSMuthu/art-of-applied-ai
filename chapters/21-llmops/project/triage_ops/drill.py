"""uv run python -m triage_ops.drill: a bad release and a dead model, on a quiet day.

It works in an empty folder of its own, with chapter 5's tickets and your real model.
"""

import json
import os
import shutil
import sqlite3
import tempfile
from pathlib import Path

import yaml
from triage import core
from triage.eval import DATA

from triage_ops import gate, labels, release, watch
from triage_ops.store import Store

SHORT = """You triage support tickets. Reply with JSON only:
{"category": "<billing, bug, account, how_to or feature_request>",
 "urgency": "<high, normal or low>"}"""


def prepare(folder):
    """v3 is the change that somebody makes on a Friday: "the model knows that"."""
    prompts = shutil.copytree(core.PROMPTS, folder / "prompts")
    v3 = core.load_prompt("v1") | {"version": "v3", "system": SHORT, "examples": []}
    (prompts / "v3.yaml").write_text(yaml.safe_dump(v3))
    core.PROMPTS, release.FILE = prompts, folder / "release.json"
    return Store(folder / "triage.db")


def one_ticket(ticket, store):
    """Label it, and then a colleague looks at it and corrects it if it's wrong."""
    got = labels.label(ticket["text"], f"customer-{ticket['id'].lower()}", store)
    if (got["category"], got["urgency"]) != (ticket["category"], ticket["urgency"]):
        store.correct(got["id"], ticket["category"], ticket["urgency"])
    return got


def main():
    tickets = [json.loads(line) for line in DATA.read_text().splitlines() if line]
    with tempfile.TemporaryDirectory() as folder:
        store = prepare(Path(folder))
        print("1. the gate looks at v3")
        found = gate.check("v3", "v1", tickets, sqlite3.connect(":memory:"))
        print(f"   {len(found['fixed'])} repaired, {len(found['broken'])} broken, "
              f"{found['calls']} calls: {'ok' if found['ok'] else 'STOP'}")
        print("2. somebody is in a hurry, and half of the customers get it anyway")
        release.change("drill", "it's only a shorter prompt", canary="v3", percent=50)
        for n, ticket in enumerate(tickets, 1):
            one_ticket(ticket, store)
            if n % 5 == 0:
                line = watch.look(store)
                print(f"   after {n:2} tickets: {line}")
                if not release.load()["canary"]:
                    break
        if release.load()["canary"]:
            print("   too few to be sure. A person remembers step 1 and takes it back")
            release.change("drill", f"it broke {len(found['broken'])} tickets in the "
                           "gate", canary=None, percent=0)
        print("3. the server with the model is gone")
        os.environ["OLLAMA_API_BASE"] = "http://localhost:9"
        got = one_ticket(tickets[0], store)
        print(f"   {got['category']}, {got['urgency']}, by {got['who']}")
        print("4. a person turns the switch")
        release.change("drill", "we'll do it by hand", mode="off")
        got = one_ticket(tickets[0], store)
        print(f"   {got['category']}, by a {got['who']}, after {got['ms']} ms")
        print("\nwhat the file remembers")
        for entry in release.load()["history"]:
            print(f"   {entry['who']}: {entry['why']}")


if __name__ == "__main__":
    main()
