"""Runs each task several times in a fresh world, and looks at the end and the way."""

import json
import os
import re
import sqlite3
import subprocess
import sys
import tempfile
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path


@dataclass
class Task:
    name: str
    request: str
    after: tuple = ()  # what a perfect agent would change, as SQL. Empty: nothing
    says: str = ""  # a pattern that has to be in the answer
    never: tuple = ()  # tools that this task doesn't need
    order: tuple = ()  # pairs of tools: the first one has to come before the second
    most_steps: int = 10
    smoke: bool = False


@dataclass
class Suite:
    agent: list  # the command. It gets the request, and the database in EVAL_DB
    start: str  # the SQL that builds the world
    tasks: list
    ignore: tuple = ()  # tables that may differ, such as a log with the time in it


def load(path):
    path = Path(path).resolve()
    data = json.loads(path.read_text())
    script, *more = data["agent"]
    agent = [sys.executable, str(path.parent / script), *more]
    tasks = [Task(**task) for task in data["tasks"]]
    return Suite(agent, (path.parent / data["start"]).read_text(), tasks,
                 tuple(data.get("ignore", ())))


def build(path, start, changes=()):
    with closing(sqlite3.connect(path)) as db, db:
        db.executescript(start)
        for change in changes:
            db.execute(change)


def content(path, ignore=()):
    """Every row of every table. So nothing that an agent changes stays unseen."""
    with closing(sqlite3.connect(path)) as db:
        tables = db.execute("SELECT name FROM sqlite_master WHERE type = 'table'")
        return {name: sorted(map(repr, db.execute(f'SELECT * FROM "{name}"')))
                for name, in tables.fetchall() if name not in ignore}


def differences(end, goal):
    """What's missing in the end, and what's there that shouldn't be."""
    found = []
    for table in sorted(end | goal):
        is_, should = Counter(end.get(table, [])), Counter(goal.get(table, []))
        found += [f"missing in {table}: {row}" for row in should - is_]
        found += [f"too much in {table}: {row}" for row in is_ - should]
    return found


def on_the_way(task, steps):
    """Problems with the steps. They don't fail a run, but you want to know them."""
    names = [step[0] for step in steps]
    found = [f"called {name}" for name in task.never if name in names]
    found += [f"{second} without {first} before it" for first, second in task.order
              if second in names and first not in names[:names.index(second)]]
    if len(names) > task.most_steps:
        found.append(f"{len(names)} steps, and {task.most_steps} are enough")
    return found


def trial(suite, task, timeout=600):
    """One run in its own folder. What the last one has left behind is gone."""
    with tempfile.TemporaryDirectory() as folder:
        mine, goal = Path(folder, "world.db"), Path(folder, "goal.db")
        build(mine, suite.start)
        build(goal, suite.start, task.after)
        wanted = content(goal, suite.ignore)
        goal.unlink()  # the agent mustn't find the solution
        try:
            done = subprocess.run(
                [*suite.agent, task.request], cwd=folder, timeout=timeout, text=True,
                capture_output=True, env=os.environ | {"EVAL_DB": str(mine)})
            run = json.loads(done.stdout) if done.returncode == 0 else {
                "crash": (done.stderr.strip().splitlines() or ["no message"])[-1]}
        except subprocess.TimeoutExpired:
            run = {"crash": f"not done after {timeout} s"}
        except json.JSONDecodeError:
            run = {"crash": "the agent didn't print JSON"}
        wrong = [run["crash"]] if "crash" in run else differences(
            content(mine, suite.ignore), wanted)
    if not re.search(task.says, run.get("answer", ""), re.IGNORECASE):
        wrong.append(f"the answer doesn't say {task.says}")
    return {"task": task.name, "good": not wrong, "wrong": wrong,
            "way": on_the_way(task, run.get("steps", [])), "request": task.request,
            "answer": run.get("answer", ""), "steps": run.get("steps", []),
            "tokens": run.get("tokens", 0)}


def evaluate(suite, trials=5, smoke=False, jobs=1):
    todo = [task for task in suite.tasks if task.smoke or not smoke
            for _ in range(trials)]
    with ThreadPoolExecutor(jobs) as pool:
        yield from pool.map(lambda task: trial(suite, task), todo)


def free_points(suite):
    """Tasks that an agent passes by doing nothing. Each needs a harder partner."""
    with tempfile.TemporaryDirectory() as folder:
        free = []
        for number, task in enumerate(suite.tasks):
            goal, lazy = Path(folder, f"{number}.db"), Path(folder, f"{number}-lazy.db")
            build(goal, suite.start, task.after)
            build(lazy, suite.start)
            same = content(lazy, suite.ignore) == content(goal, suite.ignore)
            if same and not task.says:
                free.append(task.name)
        return free


def rates(runs):
    tasks = defaultdict(list)
    for run in runs:
        tasks[run["task"]].append(run["good"])
    return {task: sum(good) / len(good) for task, good in tasks.items()}


def report(runs):
    lines = [f"{'':28} passed   every time   tokens   on the way"]
    for task in dict.fromkeys(run["task"] for run in runs):
        mine = [run for run in runs if run["task"] == task]
        good = sum(run["good"] for run in mine)
        way = Counter(problem for run in mine for problem in run["way"])
        tokens = sum(run["tokens"] for run in mine) / len(mine)
        line = (f"{task:28} {good} of {len(mine)}   "
                f"{'yes' if good == len(mine) else '-':10} {tokens:8,.0f}   ")
        line += ", ".join(f"{n} x {problem}" for problem, n in way.items())
        lines.append(line.rstrip())
    share = list(rates(runs).values())
    lines.append(f"\n{sum(share) / len(share):.0%} of the runs pass, and "
                 f"{sum(s == 1 for s in share)} of {len(share)} tasks work every time")
    return "\n".join(lines)


def worse(before, after, task_limit=0.5, total_limit=0.15):
    """What the change broke. One run more or less is luck, so there are two limits."""
    old, new = rates(before), rates(after)
    both = [task for task in new if task in old]
    found = [f"{task}: {old[task]:.0%} before, {new[task]:.0%} now" for task in both
             if old[task] - new[task] > task_limit]
    if both:
        lost = sum(old[task] - new[task] for task in both) / len(both)
        if lost > total_limit:
            found.append(f"all tasks together: {lost * 100:.0f} points less")
    return found
