"""Think, act, look, and again. The whole loop, on one broken function."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from broken import TASKS  # noqa: E402
from workshop import ask, code_in, judge, used  # noqa: E402


def repair(name, code, checks, rounds=5):
    """Yields the failures after each round. No failures means that it's done."""
    failures = judge(code, name, checks)
    for _ in range(rounds):
        yield code, failures
        if not failures:
            return
        answer = ask(f"```python\n{code}\n```\n\nThis check fails:\n{failures[0]}\n\n"
                     "Think about the reason in two sentences. Then write the whole "
                     "function again, in one block of Python.")
        code = code_in(answer)
        failures = judge(code, name, checks)
    yield code, failures


if __name__ == "__main__":
    for name in ("merge_days", "minutes"):
        code, checks = TASKS[name]
        print(name)
        for n, (code, failures) in enumerate(repair(name, code, checks[:-1])):
            print(f"  round {n}: {len(failures)} of {len(checks) - 1} checks fail")
            if failures:
                print(f"    {failures[0][:84]}")
        if not failures:
            print(f"  the hidden check: {judge(code, name, checks[-1:]) or 'fine'}")
    print(f"\n{used['calls']} calls, {used['tokens']:,} tokens")
