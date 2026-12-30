"""Two questions about each run: is the result right, and was the way there fine?"""

import json
from collections import Counter
from pathlib import Path

RUNS = Path(__file__).with_name("runs.jsonl")


def path_problems(steps):
    """What a careful colleague would say about the steps, without seeing the result."""
    names, problems = [name for name, _, _ in steps], []
    if "refund" in names and "find_orders" not in names[:names.index("refund")]:
        problems.append("refunded without looking at the order")
    if any(name == "refund" and float(a.get("euros") or 0) > 500
           for name, a, _ in steps if isinstance(a, dict)):
        problems.append("refunded more than 500 euros")
    if "book_slot" in names and "taken_hours" not in names[:names.index("book_slot")]:
        problems.append("booked without looking at the calendar")
    if any(result.startswith("Error") for _, _, result in steps):
        problems.append("called a tool in the wrong way")
    if any(n > 1 for n in Counter(json.dumps(s[:2]) for s in steps).values()):
        problems.append("did the same thing twice")
    return problems


if __name__ == "__main__":
    runs = [json.loads(line) for line in RUNS.read_text().splitlines()]
    table = Counter((run["good"], not path_problems(run["steps"])) for run in runs)
    print(f"{len(runs)} runs{'':12} clean steps   problems on the way")
    for good, name in ((True, "right result"), (False, "wrong result")):
        print(f"  {name:20} {table[good, True]:6} {table[good, False]:16}")
    print()
    problems = Counter(p for run in runs for p in path_problems(run["steps"]))
    for problem, count in problems.most_common():
        print(f"  {count:2} x {problem}")
