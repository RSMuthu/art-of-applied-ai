"""Which version does a customer get? One small file decides, read each time."""

import hashlib
import json
import os
import time
from pathlib import Path

FILE = Path(os.getenv("TRIAGE_RELEASE", "release.json"))
FIRST = {"mode": "model", "stable": "v1", "canary": None, "percent": 0, "since": 0,
         "history": []}
MODES = ("model", "rules", "off")


def load():
    return json.loads(FILE.read_text()) if FILE.exists() else dict(FIRST)


def change(who, why, **new):
    """Every change says who and why. At 3 in the morning, nobody remembers that."""
    now = load()
    if new.get("mode", now["mode"]) not in MODES:
        raise ValueError(f"mode has to be one of {MODES}")
    if not 0 <= new.get("percent", 0) <= 100:
        raise ValueError("percent has to be between 0 and 100")
    entry = {"at": time.time(), "who": who, "why": why, **new}
    now |= new | {"since": entry["at"], "history": now["history"][-99:] + [entry]}
    half = FILE.with_suffix(".half")  # nobody ever reads a file that's half written
    half.write_text(json.dumps(now, indent=2))
    half.replace(FILE)
    return now


def version_for(customer, release):
    """The same customer keeps the same version for as long as the canary runs."""
    if not release["canary"]:
        return release["stable"]
    name = f"{release['canary']}/{customer}".encode()
    lucky = int(hashlib.sha256(name).hexdigest(), 16) % 100 < release["percent"]
    return release["canary"] if lucky else release["stable"]
