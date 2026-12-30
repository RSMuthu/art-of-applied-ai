"""Score a prompt version on the labelled tickets; exit 1 below the bar.

CI runs this before a prompt ships:

    uv run python -m triage.eval --prompt v2 --min 0.70
"""

import argparse
import json
import sys
from pathlib import Path

from triage.core import classify

DATA = Path(__file__).resolve().parents[2] / "data" / "tickets.jsonl"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--prompt", default="v1")
    ap.add_argument("--min", type=float, default=0.75,
                    help="lowest share of tickets with both labels right")
    args = ap.parse_args()

    lines = DATA.read_text().splitlines()
    tickets = [json.loads(line) for line in lines if line.strip()]
    hits = tokens = ms = 0
    for t in tickets:
        r = classify(t["text"], args.prompt)
        ok = (r.category, r.urgency) == (t["category"], t["urgency"])
        hits, tokens, ms = hits + ok, tokens + r.prompt_tokens, ms + r.latency_ms
        if not ok:
            want, got = f"{t['category']}/{t['urgency']}", f"{r.category}/{r.urgency}"
            print(f"miss {t['id']}: want {want}, got {got}")
    score = hits / len(tickets)
    n = len(tickets)
    print(
        f"{args.prompt}: {score:.0%} correct (bar {args.min:.0%}), "
        f"{tokens / n:.0f} prompt tokens and {ms / n:.0f} ms per ticket"
    )
    sys.exit(score < args.min)


if __name__ == "__main__":
    main()
