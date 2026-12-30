"""One place before each tool call, and one after it. Three rules hang there."""

import re
import sys
import tempfile
from collections import Counter
from importlib import import_module
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import drive  # noqa: E402

run_tool = import_module("02_harness").run_tool
SECRET = re.compile(r"\b(?:kes|sk|ghp)[-_][\w-]{12,}")


def not_twice():
    """A model that asks for the same thing again gets a remark, and no result."""
    seen = Counter()

    def before(name, arguments):
        seen[name, arguments] += 1
        if seen[name, arguments] > 2:
            return "You've done exactly this twice. Try another way, or give up."
    return before


def no_secrets(name, arguments, result):
    """Whatever looks like a key never gets to the model, nor into the trace."""
    return SECRET.sub("[secret]", result)


def log(lines):
    def after(name, arguments, result):
        lines.append(f"{name} {arguments} -> {len(result)} characters")
        return result
    return after


def hooked(tools, name, arguments, before=(), after=()):
    """The one place that every call goes through."""
    for hook in before:
        if remark := hook(name, arguments):
            return f"Error: {remark}"
    result = run_tool(tools, name, arguments)
    for hook in after:
        result = hook(name, arguments, result)
    return result


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        tools, lines = drive.tools(drive.make(folder)), []
        rules = {"before": [not_twice()], "after": [no_secrets, log(lines)]}
        print(hooked(tools, "read_file", '{"path": ".env"}', **rules))
        for _ in range(3):
            print(hooked(tools, "read_file", '{"path": "reports/q1.md"}', **rules)[:78])
        print("\nthe log:")
        print("\n".join(f"  {line}" for line in lines))
