"""The model is down, or it's wrong. What do the customers get, and how fast?"""

import json
import re
import tempfile
import time
from pathlib import Path

import desk

RULES = [  # the first one that fits decides. Dull, free, and always there
    ("billing", r"charg|refund|bill|price|plan|receipt|tax|\$"),
    ("account", r"log ?in|password|2fa|access|owner|delete|email address|user"),
    ("feature_request", r"would love|please add|could you add|support for|wish"),
    ("how_to", r"how (do|can|to)|where|is there a way|can i"),
]
URGENT = r"nobody|can't|cannot|locked|asap|today|down|urgent"


def rules(ticket):
    text = ticket.lower()
    category = next((c for c, words in RULES if re.search(words, text)), "bug")
    return category, "high" if re.search(URGENT, text) else "normal"


def model(ticket, server=None):
    reply = desk.litellm.completion(
        model=desk.MODEL, api_base=server, timeout=5, max_retries=0,
        temperature=0, max_tokens=60,
        messages=desk.triage.render(desk.triage.load_prompt("v1"), ticket))
    found = desk.triage.Labels.model_validate_json(
        desk.triage.last_json(reply.choices[0].message.content))
    return found.category, found.urgency


def label(ticket, switches, server=None):
    """Reads the switch for each ticket, so that nobody has to deploy anything."""
    mode = json.loads(switches.read_text())["labels"]
    if mode == "model":
        try:
            return *model(ticket, server), "model"
        except Exception as e:  # a dead server, a slow one, or nonsense
            return *rules(ticket), f"rules, after {type(e).__name__}"
    if mode == "rules":
        return *rules(ticket), "rules"
    return "unsorted", "normal", "a person"


if __name__ == "__main__":
    switches = Path(tempfile.mkdtemp()) / "switches.json"
    text = desk.TICKETS[0]["text"]
    for name, mode, server in (("a normal day", "model", None),
                               ("the server is down", "model", "http://localhost:9"),
                               ("switch on rules", "rules", None),
                               ("switch off", "off", None)):
        switches.write_text(json.dumps({"labels": mode}))
        start = time.perf_counter()
        category, urgency, who = label(text, switches, server)
        ms = (time.perf_counter() - start) * 1000
        print(f"{name:20} {category + ', ' + urgency:18} {ms:5.0f} ms   by {who}")
    good = [rules(t["text"]) == (t["category"], t["urgency"]) for t in desk.TICKETS]
    category = [rules(t["text"])[0] == t["category"] for t in desk.TICKETS]
    print(f"\nthe rules alone: {sum(category)} of {len(good)} categories, "
          f"{sum(good)} with both labels")
