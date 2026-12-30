"""Summarise a summary again and again, or go back to the source each time."""

import sys
from importlib import import_module
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from conversation import TURNS  # noqa: E402

four = import_module("02_four_memories")
MUST_KEEP = ["Priya", "Leeds", "Northwind", "Baker", "14 days", "email", "GB 482"]
STEP = 2


def summarize(text):
    prompt = ("Summarize this for an assistant who takes over the chat. "
              "At most 80 words.\n\n" + text)
    return four.ask([{"role": "user", "content": prompt}], max_tokens=160)[0]


if __name__ == "__main__":
    rolling = ""
    print("turns   kept of 7: rolling   from the source")
    for end in range(STEP, len(TURNS) + 1, STEP):
        new = four.transcript(TURNS[end - STEP:end])
        rolling = summarize(f"Summary so far: {rolling}\n\nNew messages:\n{new}")
        if end % 6 == 0:
            fresh = summarize(four.transcript(TURNS[:end]))
            kept = [sum(k in s for k in MUST_KEEP) for s in (rolling, fresh)]
            print(f"{end:5} {kept[0]:20} {kept[1]:17}", flush=True)
    print(f"\nROLLING\n{rolling}\n\nFROM THE SOURCE\n{fresh}")
