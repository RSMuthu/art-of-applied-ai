"""Three ways to repair twelve functions: once, with a second look, and with checks."""

import sys
from importlib import import_module
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from broken import TASKS  # noqa: E402
from workshop import ask, code_in, judge, used  # noqa: E402

repair = import_module("01_the_loop").repair


def once(name, code, checks):
    return code_in(ask(f"```python\n{code}\n```\n\nThis function has a bug. Write it "
                       "again without the bug, in one block of Python."))


def second_look(name, code, checks):
    """The model reads its own work three times. Nobody tells it what's wrong."""
    code = once(name, code, checks)
    for _ in range(3):
        code = code_in(ask(f"```python\n{code}\n```\n\nReview this function carefully. "
                           "If you find a mistake, repair it. Then write the whole "
                           "function again, in one block of Python."))
    return code


def with_checks(name, code, checks):
    *_, (code, _) = repair(name, code, checks, rounds=4)
    return code


if __name__ == "__main__":
    print("way              repaired   calls   tokens")
    for way in (once, second_look, with_checks):
        used.update(calls=0, tokens=0)
        good = []
        for name, (code, checks) in TASKS.items():
            better = way(name, code, checks[:-1])  # the last check stays hidden
            good.append(not judge(better, name, checks))
        print(f"{way.__name__.replace('_', ' '):15} {sum(good):3} of {len(good)} "
              f"{used['calls']:7} {used['tokens']:8,}", flush=True)
