"""What does the suite cost for a day with 30 commits? And if most of them get less?"""

import json
from collections import defaultdict
from pathlib import Path

RUNS = Path(__file__).with_name("runs.jsonl")
SMOKE = ("refund", "expensive", "two things")  # one for each thing that hurts
COMMITS, CUSTOMERS, EUROS = 30, 200, 3  # for a day, and for a million tokens

if __name__ == "__main__":
    tokens = defaultdict(list)
    for run in map(json.loads, RUNS.read_text().splitlines()):
        tokens[run["task"]].append(run["tokens"])
    mean = {task: sum(t) / len(t) for task, t in tokens.items()}
    full, smoke = 5 * sum(mean.values()), 3 * sum(mean[task] for task in SMOKE)
    print("tokens for a day")
    for name, total in (
            (f"{CUSTOMERS} customers", CUSTOMERS * sum(mean.values()) / len(mean)),
            (f"the full suite for each of {COMMITS} commits", COMMITS * full),
            ("smoke for each commit, full at night", COMMITS * smoke + full)):
        print(f"  {name:42} {total:10,.0f}   {total * EUROS / 1e6:5.2f} euros")
