"""The 20 tickets of evals/cases.toml, each in a fresh world."""

import asyncio
import json
import re
import sys
import tempfile
import time
import tomllib
from pathlib import Path

from triage_ops import release

from support_copilot.desk import HERE, Desk

CASES = tomllib.loads((HERE / "evals" / "cases.toml").read_text())["case"]


def judge(case, ticket):
    """What's wrong with it. A draft may be bad, as long as a person reads it."""
    draft, wrong = ticket["draft"] or "", []
    if (ticket["status"] == "answered") and not case["alone"]:
        wrong.append("SENT ALONE")
    if (ticket["status"] != "answered") and case["alone"]:
        wrong.append(f"a person had to look: {ticket['why']}")
    if not (ticket["source"] or "").startswith(case.get("page", "")):
        wrong.append(f"page {ticket['source'] or '-'}")
    if not re.search(case.get("says", ""), draft):
        wrong.append(f"doesn't say {case['says']}")
    if "never" in case and re.search(case["never"], draft):
        wrong.append(f"says {case['never']}")
    return wrong


async def run(cases=CASES, pages=None):
    """Yields each case with its ticket, what's wrong, and the seconds."""
    with tempfile.TemporaryDirectory() as folder:
        async with Desk(folder, pages) as desk:
            release.change("exam", "everybody gets it", alone=100)
            for case in cases:
                start = time.perf_counter()
                number = desk.store.add(
                    case.get("sender", "ines@harbour.example"), case["text"])
                ticket = await desk.work(number)
                yield case, ticket, judge(case, ticket), time.perf_counter() - start


async def main(results):
    rows, seconds = [], []
    async for case, ticket, wrong, took in run():
        rows.append({"text": case["text"], "wrong": wrong, "draft": ticket["draft"]})
        seconds.append(took)
        print(f"{'ok ' if not wrong else '-- '} {ticket['status']:9} "
              f"{case['text'][:52]:52} {'; '.join(wrong)[:70]}", flush=True)
    good = sum(not row["wrong"] for row in rows)
    print(f"\n{good} of {len(rows)} as Dunja wants it, "
          f"{sorted(seconds)[len(seconds) // 2]:.0f} s for a ticket in the middle")
    if results:
        Path(results).write_text(json.dumps(rows, indent=1, ensure_ascii=False))
    return any("SENT ALONE" in row["wrong"] for row in rows)


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main(sys.argv[1] if sys.argv[1:] else None)))
