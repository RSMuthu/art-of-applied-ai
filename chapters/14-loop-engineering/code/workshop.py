"""What each loop in this chapter needs: a model, and a judge that runs the code."""

import os
import re

os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
import litellm  # noqa: E402
from pydantic_monty import Monty, MontyError  # noqa: E402

MODEL = os.getenv("COURSE_MODEL", "ollama_chat/llama3.1:8b")
LIMITS = {"max_feed_duration_secs": 1.0, "max_memory": 20_000_000}
used = {"calls": 0, "tokens": 0}


def ask(messages, words=600):
    if isinstance(messages, str):
        messages = [{"role": "user", "content": messages}]
    reply = litellm.completion(model=MODEL, messages=messages, temperature=0,
                               max_tokens=words, timeout=300, num_ctx=8192)
    used["calls"] += 1
    used["tokens"] += reply.usage.total_tokens
    return reply.choices[0].message.content


def code_in(text):
    """The last block of code in an answer."""
    found = re.findall(r"```(?:python)?\n(.*?)```", text, re.S)
    return (found[-1] if found else text).strip()


def judge(code, name, checks):
    """Run a function that a model wrote, in a sandbox. Every line is one failure."""
    failures = []
    with Monty() as pool:
        for arguments, right in checks:
            call = f"{name}({', '.join(map(repr, arguments))})"
            try:
                with pool.checkout(limits=LIMITS) as session:
                    got = session.feed_run(f"{code}\n{call}")
                if got != right:
                    failures.append(f"{call} should be {right!r}, and it's {got!r}")
            except MontyError as error:
                failures.append(f"{call} should be {right!r}: {error}")
    return failures


if __name__ == "__main__":
    from broken import TASKS
    for name, (code, checks) in TASKS.items():
        print(f"{name:14} {len(judge(code, name, checks))} of {len(checks)} fail")
