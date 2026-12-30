"""python -m research_desk ask <folder> "<question>", and later: decide <job> yes"""

import argparse
import re
import sys
from datetime import datetime
from pathlib import Path

from .desk import Desk

JOBS = Path("jobs")


def show(desk, report):
    published = Path(desk.job["outbox"]) / f"{desk.folder.name}.md"
    if report is not None:
        gap = ", ".join(desk.job["skipped"]) or "nothing"
        print(f"\n{report}\n\nNot read: {gap}\nPublish this? "
              f"python -m research_desk decide {desk.folder.name} yes"
              f"\n  or: decide {desk.folder.name} no \"what has to change\"")
    elif published.exists():
        print(f"Published: {published}")
    else:
        print(f"The editor has stopped, and nothing is published. See {desk.folder}")


def main():
    parser = argparse.ArgumentParser(prog="research_desk")
    commands = parser.add_subparsers(dest="command", required=True)
    ask = commands.add_parser("ask")
    ask.add_argument("documents", type=Path)
    ask.add_argument("question")
    go_on = commands.add_parser("resume")
    decide = commands.add_parser("decide")
    for command in (go_on, decide):
        command.add_argument("job")
    decide.add_argument("answer", choices=["yes", "no"])
    decide.add_argument("reason", nargs="?", default="")
    given = parser.parse_args()

    if given.command == "ask":
        desk = Desk(JOBS / f"{datetime.now():%Y%m%d-%H%M%S}")
        desk.plan(given.question, given.documents, "published")
        print(f"job {desk.folder.name}: {len(desk.job['files'])} documents to read")
    else:
        known = re.fullmatch(r"\d{8}-\d{6}", given.job) and (JOBS / given.job).is_dir()
        if not known:
            sys.exit(f"There's no job {given.job!r} in {JOBS}/")
        desk = Desk(JOBS / given.job)
    if given.command == "decide":
        return show(desk, desk.decide(given.answer == "yes", given.reason))
    for name in desk.read():
        print(f"  [x] {name}", flush=True)
    show(desk, desk.edit())


if __name__ == "__main__":
    main()
