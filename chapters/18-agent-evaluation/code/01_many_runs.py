"""The same agent, the same eight tasks, five times. Every run is saved."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from shop import TASKS, agent, new_world, state  # noqa: E402

RUNS = Path(__file__).with_name("runs.jsonl")

if __name__ == "__main__":
    with RUNS.open("w") as file:
        for name, (request, goal) in TASKS.items():
            line = ""
            for trial in range(5):
                db = new_world()  # nobody finds what the last run has left behind
                answer, steps, tokens = agent(db, request)
                good = state(db) == goal
                line += "+" if good else "-"
                file.write(json.dumps({
                    "task": name, "good": good, "state": state(db), "answer": answer,
                    "steps": steps, "tokens": tokens}) + "\n")
            print(f"{name:12} {' '.join(line)}   {line.count('+')} of 5", flush=True)
