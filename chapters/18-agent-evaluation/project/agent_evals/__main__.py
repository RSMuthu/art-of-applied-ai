"""python -m agent_evals check suites/tickets.json
python -m agent_evals run suites/tickets.json [--trials 5] [--smoke] [--jobs 1]
                       [--save runs.jsonl] [--baseline baseline.jsonl]
python -m agent_evals judge runs.jsonl"""

import argparse
import json
import sys
from pathlib import Path

from agent_evals import core

parser = argparse.ArgumentParser(prog="agent_evals", usage=__doc__)
parser.add_argument("what", choices=("check", "run", "judge"))
parser.add_argument("file")
parser.add_argument("--trials", type=int, default=5)
parser.add_argument("--jobs", type=int, default=1)
parser.add_argument("--smoke", action="store_true")
parser.add_argument("--save")
parser.add_argument("--baseline")
args = parser.parse_args()


def read(path):
    return [json.loads(line) for line in Path(path).read_text().splitlines()]


if args.what == "check":
    suite = core.load(args.file)
    free = core.free_points(suite)
    print(f"{len(suite.tasks)} tasks. An agent that does nothing passes "
          f"{len(free)}: {', '.join(free) or 'none'}")
elif args.what == "run":
    runs = []
    save = open(args.save, "w") if args.save else None
    for run in core.evaluate(core.load(args.file), args.trials, args.smoke, args.jobs):
        runs.append(run)
        print("." if run["good"] else "x", end="", file=sys.stderr, flush=True)
        if save:
            print(json.dumps(run), file=save, flush=True)
    print(f"\n{core.report(runs)}")
    broken = core.worse(read(args.baseline), runs) if args.baseline else []
    print("".join(f"\nBROKEN {line}" for line in broken))
    sys.exit(bool(broken))
else:
    from agent_evals import judge
    same, total = judge.exam()
    print(f"the judge agrees with the labels in {same} of {total}")
    if same < 0.8 * total:
        sys.exit("That's not enough. Read the runs yourself, or take a larger judge.")
    for run in read(args.file):
        if run["answer"] and not judge.true_message(run["steps"], run["answer"]):
            print(f"\n{run['task']}\n  {run['answer'].strip()}")
            print("".join(f"  {step}\n" for step in run["steps"]), end="")
