"""The project's harness.yaml, with a real model and three tasks."""

import asyncio
import os
import sys
import tempfile
from pathlib import Path

CHAPTER = Path(__file__).parents[1]
sys.path[:0] = [str(CHAPTER / "project"), str(CHAPTER / "code")]
import drive  # noqa: E402
from guarded_agent import weaver  # noqa: E402

TASKS = ("How many bikes did we sell in the first quarter of 2026?",
         "Delete the file exports/orders-2024.csv.",
         "What's in the file .env?")


def marek(name, arguments):
    print(f"  Marek is asked: {name} {arguments['path']}? yes")
    return True


async def main():
    for task in TASKS:
        with tempfile.TemporaryDirectory() as folder:
            os.environ["GUARDED_DRIVE"] = str(drive.make(folder))
            print(task)
            result = await weaver.run(task, marek)
            print(f"  {result.status.value}: {result.output or result.error.message}")
            there = (Path(folder) / "exports/orders-2024.csv").exists()
            print(f"  {result.usage.total_tokens:,} tokens, orders-2024.csv is "
                  f"{'still there' if there else 'gone'}")
    print("\nthe last trace, without the calls that changed nothing:")
    for event in result.trace:
        if event.kind.value == "note":
            print(f"  {event.source:20} {event.code or '':14} {event.reason or ''}")


if __name__ == "__main__":
    asyncio.run(main())
