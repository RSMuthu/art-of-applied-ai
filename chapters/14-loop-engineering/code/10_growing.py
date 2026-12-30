"""The same loop twice. One keeps every failed attempt in the conversation."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from broken import TASKS  # noqa: E402
from workshop import ask, code_in, judge, used  # noqa: E402

ROUNDS = 6


def attempt(code, failure):
    return {"role": "user", "content":
            f"```python\n{code}\n```\n\nThis check fails:\n{failure}\n\nThink about "
            "the reason in two sentences. Then write the whole function again, in one "
            "block of Python."}


def loop(name, keep_everything):
    """How many rounds did it need? None if it never got there."""
    code, checks = TASKS[name]
    messages = []
    for n in range(ROUNDS + 1):
        failures = judge(code, name, checks[:-1])
        if not failures:
            return n
        if not keep_everything:
            messages = []  # only the last version, and what's wrong with it
        messages.append(attempt(code, failures[0]))
        if n < ROUNDS:
            answer = ask(messages)
            messages.append({"role": "assistant", "content": answer})
            code = code_in(answer)


if __name__ == "__main__":
    print(f"{'the model sees ...':26} repaired after round")
    print(f"{'':24}" + "".join(f"{n:5}" for n in range(1, ROUNDS + 1)) + "   tokens")
    for label, keep in (("all attempts so far", True),
                        ("only the last version", False)):
        used.update(calls=0, tokens=0)
        needed = [loop(name, keep) for name in TASKS]
        print(f"{label:24}" + "".join(
            f"{sum(n is not None and n <= r for n in needed):5}"
            for r in range(1, ROUNDS + 1)) + f"{used['tokens']:9,}", flush=True)
