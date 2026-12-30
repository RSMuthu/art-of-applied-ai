"""What does our lock file promise? Exact versions, their hashes, and a minimum age."""

import tomllib
from collections import Counter
from datetime import datetime
from pathlib import Path

ROOT = next(p for p in Path(__file__).resolve().parents if (p / "uv.lock").exists())


def check(lock):
    """Count what's pinned, and find the youngest file."""
    found, dates = Counter(), []
    for package in lock["package"]:
        files = [*package.get("wheels", []), package.get("sdist")]
        files = [f for f in files if f]
        if not files:  # our own project
            continue
        found["packages"] += 1
        found["files"] += len(files)
        found["files without a hash"] += sum("hash" not in f for f in files)
        found["not from PyPI"] += "https://pypi.org" not in str(package["source"])
        dates += [(f["upload-time"], package["name"]) for f in files
                  if "upload-time" in f]
    return found, max(dates)


if __name__ == "__main__":
    settings = tomllib.loads((ROOT / "pyproject.toml").read_text())
    asked = settings["project"]["dependencies"] + [
        p for group in settings["dependency-groups"].values() for p in group]
    found, (newest, name) = check(tomllib.loads((ROOT / "uv.lock").read_text()))
    limit = settings["tool"]["uv"]["exclude-newer"]
    print(f"{'we asked for':22}{len(asked):>6}")
    for what in ("packages", "files", "files without a hash", "not from PyPI"):
        print(f"{what:22}{found[what]:>6,}")
    print(f"\nnothing after {limit[:10]}, and the youngest is {name}, "
          f"{datetime.fromisoformat(newest):%d %B}")
