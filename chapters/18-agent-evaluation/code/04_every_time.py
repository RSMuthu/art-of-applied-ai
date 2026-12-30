"""Works once in five tries, or works five times out of five. Two different products."""

import json
from collections import defaultdict
from math import comb
from pathlib import Path

RUNS = Path(__file__).with_name("runs.jsonl")


def at_least_once(good, n, k):
    """pass@k: draw k of the n runs. How likely is it that at least one is good?"""
    return 1 - comb(n - good, k) / comb(n, k)


def every_time(good, n, k):
    """pass^k: draw k of the n runs. How likely is it that all of them are good?"""
    return comb(good, k) / comb(n, k)


if __name__ == "__main__":
    tasks = defaultdict(list)
    for run in map(json.loads, RUNS.read_text().splitlines()):
        tasks[run["task"]].append(run["good"])
    print(f"{'':12} passed   " + "".join(f"pass@{k}  pass^{k}  " for k in (1, 3, 5)))
    total = defaultdict(float)
    for name, runs in tasks.items():
        row = ""
        for k in (1, 3, 5):
            once = at_least_once(sum(runs), len(runs), k)
            every = every_time(sum(runs), len(runs), k)
            total[k, "@"], total[k, "^"] = total[k, "@"] + once, total[k, "^"] + every
            row += f"{once:6.0%} {every:7.0%}  "
        print(f"{name:12} {sum(runs)} of {len(runs)}   {row}")
    print(f"{'all tasks':12} {'':6}   " + "".join(
        f"{total[k, '@'] / len(tasks):6.0%} {total[k, '^'] / len(tasks):7.0%}  "
        for k in (1, 3, 5)))
