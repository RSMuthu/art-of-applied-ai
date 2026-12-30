"""Which models are worth a look? Those that no other model beats on everything."""

import json
from pathlib import Path

RESULTS = Path(__file__).with_name("results.json")


def points(results):
    for model, rows in results.items():
        seconds = sum(r["seconds"] for r in rows) / len(rows)
        yield model.split("/")[-1], sum(r["ok"] for r in rows) / len(rows), seconds


def frontier(models):
    """Keep a model if nobody is at least as good and as fast, and better at one."""
    return [m for m in models if not any(
        o[1] >= m[1] and o[2] <= m[2] and o[1:] != m[1:] for o in models)]


if __name__ == "__main__":
    models = sorted(points(json.loads(RESULTS.read_text())), key=lambda m: m[2])
    keep = frontier(models)
    for m in models:
        name, quality, seconds = m
        note = "on the frontier" if m in keep else "beaten: " + ", ".join(
            o[0] for o in keep if o[1] >= quality and o[2] <= seconds)
        print(f"{name:20} {quality:5.0%} {seconds:7.1f} s   {note}")
