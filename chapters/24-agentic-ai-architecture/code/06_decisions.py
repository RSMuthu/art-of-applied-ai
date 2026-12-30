"""Reads the decision records of a project, and finds the ones that won't help you."""

import re
from pathlib import Path

HERE = Path(__file__).parent
FOLDERS = (HERE / "06_old_records", HERE.parent / "project/docs/decisions")
SECTIONS = ("Status", "Context", "Options", "Decision", "Consequences",
            "Look again when")


def problems(text, names):
    """What's missing in one record?"""
    found = [f"no section \"{s}\"" for s in SECTIONS if f"\n## {s}\n" not in text]
    options = text.partition("\n## Options\n")[2].partition("\n## ")[0]
    if options and len(re.findall(r"^- ", options, re.M)) < 2:
        found.append("only one option, so nobody has decided anything")
    if len(text.split()) > 500:
        found.append("longer than a page")
    status = text.partition("\n## Status\n")[2].strip().split("\n")[0]
    other = re.search(r"replaced by (\d{4})", status, re.I)
    if other and not any(n.startswith(other[1]) for n in names):
        found.append(f"replaced by {other[1]}, and that one doesn't exist")
    if not re.match(r"(?i)proposed|accepted|replaced by", status):
        found.append(f"what does \"{status}\" mean?")
    return found


def check(folder):
    files = sorted(folder.glob("[0-9][0-9][0-9][0-9]-*.md"))
    names = [f.name for f in files]
    return {f.name: problems(f.read_text(), names) for f in files}


if __name__ == "__main__":
    for folder in FOLDERS:
        result = check(folder)
        print(folder.name)
        for name, found in result.items():
            print(f"  {name}", *(f"\n      ! {p}" for p in found), sep="")
        print(f"  {sum(map(bool, result.values()))} of {len(result)} need work\n")
