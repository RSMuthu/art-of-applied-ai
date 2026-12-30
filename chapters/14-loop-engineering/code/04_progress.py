"""Twelve repairs in one long conversation, or each with a fresh start and a file."""

import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from broken import TASKS  # noqa: E402
from workshop import ask, code_in, judge, used  # noqa: E402

TASK = "```python\n{code}\n```\n\nThis check fails:\n{failure}\n\nThink about the " \
       "reason in two sentences. Then write the whole function again, in one block " \
       "of Python."


def work_on(name, messages, tries=3):
    """Repairs one function. The messages may hold everything that was said before."""
    code, checks = TASKS[name]
    for _ in range(tries):
        failures = judge(code, name, checks[:-1])
        if not failures:
            break
        messages.append({"role": "user",
                         "content": TASK.format(code=code, failure=failures[0])})
        answer = ask(messages)
        messages.append({"role": "assistant", "content": answer})
        code = code_in(answer)
    return code


def one_conversation(file):
    messages = []
    return {name: work_on(name, messages) for name in TASKS}


def fresh_start(file, stop_after=99):
    """What's done is in the file. So any run can go on where the last one ended."""
    done = json.loads(file.read_text()) if file.exists() else {}
    for name in [n for n in TASKS if n not in done][:stop_after]:
        done[name] = work_on(name, [])
        file.write_text(json.dumps(done, indent=2))
    return done


def two_runs(file):
    fresh_start(file, stop_after=5)  # somebody closes the laptop
    print(f"    (after the first run, the file has {len(json.loads(file.read_text()))}"
          " functions)")
    return fresh_start(file)


if __name__ == "__main__":
    print("way                repaired   calls   tokens")
    for way in (one_conversation, two_runs):
        used.update(calls=0, tokens=0)
        with tempfile.TemporaryDirectory() as folder:
            done = way(Path(folder) / "progress.json")
        good = sum(not judge(done[name], name, TASKS[name][1]) for name in TASKS)
        print(f"{way.__name__.replace('_', ' '):18} {good:2} of {len(TASKS)} "
              f"{used['calls']:7} {used['tokens']:8,}", flush=True)
