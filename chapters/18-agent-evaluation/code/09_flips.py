"""Nobody changes a line, and the build is green, red, red, green. Why?"""

import json
import random
from collections import defaultdict
from pathlib import Path

RUNS = Path(__file__).with_name("runs.jsonl")


def one_build(tasks, trials, dice):
    """Draw new trials from the runs that we have. Returns the good ones."""
    return sum(dice.choice(runs) for runs in tasks.values() for _ in range(trials))


if __name__ == "__main__":
    tasks, dice = defaultdict(list), random.Random(18)
    for run in map(json.loads, RUNS.read_text().splitlines()):
        tasks[run["task"]].append(run["good"])
    print("twelve builds of the same code, each task once")
    once = [one_build(tasks, 1, dice) for _ in range(12)]
    print("  passed of 8:   " + " ".join(f"{n:3}" for n in once))
    usual = sum(sum(runs) / len(runs) for runs in tasks.values()) / len(tasks)
    print(f"\n{'':34} false alarms in 1,000 builds")
    for trials in (1, 5):
        size = len(tasks) * trials
        builds = [one_build(tasks, trials, dice) / size for _ in range(1000)]
        for name, limit in (("everything has to pass", 1.0),
                            ("not below the usual rate", usual),
                            ("at most 15 points below it", usual - 0.15)):
            alarms = sum(share < limit - 1e-9 for share in builds)
            print(f"  {trials} x each task, {name:27} {alarms:5}")
