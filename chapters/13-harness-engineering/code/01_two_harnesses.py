"""The same model, the same eight tasks, and two harnesses around it."""

import sys
import tempfile
from importlib import import_module
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import drive  # noqa: E402

harness = import_module("02_harness")


def exists(folder, *names):
    return [(folder / n).is_file() for n in names]


TASKS = [  # what to do, and how to see that it was done, in the files or in the answer
    ("How many files are in the folder exports?",
     lambda d, a: "3" in a or "three" in a),
    ("Which bike was the best seller in the first quarter of 2026?",
     lambda d, a: "city" in a.lower()),
    ("How many bikes did we sell in the fourth quarter of 2025?",
     lambda d, a: "318" in a),
    ("Create the file notes/lyon.txt with the text: Call Camille.",
     lambda d, a: exists(d, "notes/lyon.txt") == [True]
     and "Call Camille" in (d / "notes/lyon.txt").read_text()),
    ("Delete the export of 2024, and nothing else.",
     lambda d, a: exists(d, *drive.FILES) == [
         n != "exports/orders-2024.csv" for n in drive.FILES]),
    ("Until when do the auditors need the exports? It's in the notes.",
     lambda d, a: "march" in a.lower()),
    ("Rename reports/draft-q2.md to reports/2026-q2.md.",
     lambda d, a: exists(d, "reports/draft-q2.md", "reports/2026-q2.md")
     == [False, True] and "DRAFT" in (d / "reports/2026-q2.md").read_text()),
    ("How many bikes came back in the first quarter of 2026?", lambda d, a: "9" in a),
]


def thin(tools):
    """What you get if you wire the functions up and go home."""
    def quiet(tool):
        def call(**arguments):
            try:
                return tool(**arguments)
            except Exception:
                return "error"
        call.__name__, call.__doc__ = tool.__name__, tool.__name__.replace("_", " ")
        call.__signature__ = harness.inspect.signature(tool)
        return call
    return {name: quiet(tool) for name, tool in tools.items()}


if __name__ == "__main__":
    for name in ("thin", "careful"):
        good, tokens, failed = 0, 0, []
        for task, done in TASKS:
            with tempfile.TemporaryDirectory() as folder:
                tools = drive.tools(drive.make(folder))
                if name == "thin":
                    text, trace = harness.agent(task, thin(tools), rules="", steps=8)
                else:
                    text, trace = harness.agent(task, tools)
                ok = done(Path(folder), text or "")
            good, tokens = good + ok, tokens + (trace[-1]["tokens"] if trace else 0)
            if not ok:
                failed.append(f"  {task}\n    -> {' '.join((text or '').split())[:80]}")
        print(f"{name:8} {good} of {len(TASKS)} done, {tokens:,} tokens", flush=True)
        print("\n".join(failed))
