"""Run the tests, show the model one failure, try its repair, and run them again."""

import ast
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from xml.etree import ElementTree

PROMPT = """This Python function has a bug:

```python
{source}
```

A test fails:

```text
{failure}
```
{last}
Think about the reason in two sentences. Then write the whole function again, with the \
same name and the same arguments, in one block of Python."""


KEEP = ("PATH", "PYTEST_DISABLE_PLUGIN_AUTOLOAD")
RULES = ("conftest.py", "pyproject.toml", "pytest.ini", "setup.cfg")


def is_test(file):
    return file.name.startswith("test_") or "tests" in file.parts or file.name in RULES


def snapshot(folder):
    """Our own copy of everything that decides what "green" means."""
    return {p.relative_to(folder): p.read_bytes() for p in folder.rglob("*")
            if p.is_file() and is_test(p.relative_to(folder))}


def run_tests(folder, tests, seconds=60):
    """Puts our copy of the tests back, runs them, and returns (count, failures)."""
    for name, content in tests.items():
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        (folder / name).write_bytes(content)
    with tempfile.TemporaryDirectory() as out:
        report = Path(out) / "report.xml"
        try:  # this runs code that a model wrote, so it gets none of our keys
            subprocess.run(
                [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
                 f"--junitxml={report}"], cwd=folder, timeout=seconds,
                capture_output=True,
                env={k: v for k, v in os.environ.items() if k in KEEP}
                | {"PYTHONDONTWRITEBYTECODE": "1"})  # old bytecode hides a repair
        except subprocess.TimeoutExpired:
            return 0, {"all tests": f"The tests didn't end within {seconds} seconds."}
        cases = list(ElementTree.parse(report).iter("testcase"))
    failures = {}
    for case in cases:
        for kind in ("failure", "error"):
            if (found := case.find(kind)) is not None:
                failures[case.get("name")] = found.text or found.get("message")
    return len(cases), failures


def functions(folder):
    """Where each function is. Tests don't count, and nobody may repair them."""
    found = {}
    for file in sorted(folder.rglob("*.py")):
        if not is_test(file.relative_to(folder)):
            for node in ast.parse(file.read_text()).body:
                if isinstance(node, ast.FunctionDef):
                    found[node.name] = (file, node.lineno - 1, node.end_lineno)
    return found


def new_function(answer, name):
    """The function from the answer, or None if it isn't there or isn't Python."""
    blocks = re.findall(r"```(?:python)?\n(.*?)```", answer, re.S)
    try:
        tree = ast.parse(blocks[-1])
    except (IndexError, SyntaxError):
        return None
    names = [node.name for node in tree.body if isinstance(node, ast.FunctionDef)]
    return blocks[-1].strip() if name in names else None


def until_green(folder, ask, rounds=20, tokens=40_000, patience=4, say=print):
    """Returns why it stopped. `ask` takes a prompt and returns (answer, tokens)."""
    folder, spent, stuck, last, tried = Path(folder), 0, 0, {}, {}
    tests = snapshot(folder)
    total, failing = run_tests(folder, tests)
    say(f"{len(failing)} of {total} tests fail")
    for n in range(1, rounds + 1):
        if not failing:
            return "green"
        if spent >= tokens:
            return "the budget is used up"
        if stuck >= patience:
            return f"no progress for {patience} rounds"
        test = min(failing, key=lambda t: tried.get(t, 0))  # the least tried one
        tried[test] = tried.get(test, 0) + 1
        ours = functions(folder)
        name = next((f for f in ours if re.search(rf"\b{f}\(", failing[test])), None)
        if name is None:
            stuck += 1
            say(f"round {n}: {test} calls none of our functions")
            continue
        file, first, end = ours[name]
        before = file.read_text()
        lines = before.splitlines()
        hint = f"\nYour last try didn't work: {last[name]}\n" if name in last else ""
        answer, cost = ask(PROMPT.format(source="\n".join(lines[first:end]),
                                         failure=failing[test][-1500:], last=hint))
        spent += cost
        code, now = new_function(answer, name), failing
        if code:
            file.write_text("\n".join([*lines[:first], code, *lines[end:]]) + "\n")
            count, now = run_tests(folder, tests)
        # Fewer failures, no new ones, and still the same number of tests
        kept = bool(code) and count == total and now.keys() < failing.keys()
        if kept:
            failing, stuck = now, 0
            last.pop(name, None)
        else:
            file.write_text(before)
            stuck += 1
            broke = ", ".join(now.keys() - failing.keys())
            last[name] = (f"it broke {broke}" if broke else
                          now.get(test, "")[-300:] if code else "no function in it")
        say(f"round {n}: {name}, {'kept' if kept else 'taken back'}, "
            f"{len(failing)} tests still fail")
        with (folder / "until-green.jsonl").open("a") as log:
            log.write(json.dumps({"round": n, "test": test, "function": name,
                                  "kept": kept, "tokens": spent}) + "\n")
    return "green" if not failing else "too many rounds"
