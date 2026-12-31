"""Questions about many files at once: the model writes a program, Monty runs it."""

import re
from datetime import date

from pydantic_monty import CollectString, Monty, MontyError

from guarded_agent.by_hand import MODEL, litellm
from guarded_agent.drive import root

LIMITS = {"max_feed_duration_secs": 2.0, "max_memory": 20_000_000,
          "max_suspensions": 2000}
PROMPT = """Write a short Python program that answers the question. One function exists:

files() -> list[dict]
    All files, like {"path": "photos/a.jpg", "folder": "photos", "bytes": 1200,
    "month": "2026-03"}. This month is MONTH.

Use only this function and plain Python, without imports. Print the answer at the end.
Reply with one ```python block and nothing else.

Question: """


def files() -> list:
    """Names, sizes and dates. The program never gets to see what's in a file."""
    found = [p.relative_to(root()) for p in root().rglob("*") if p.is_file()]
    return [{"path": str(p), "folder": str(p.parent).split("/")[0].strip("."),
             "bytes": (root() / p).stat().st_size,
             "month": f"{date.fromtimestamp((root() / p).stat().st_mtime):%Y-%m}"}
            for p in found if p.parts[0] != ".trash"]


def run_program(code):
    if re.search(r"\bdef files\b|^\s*files\s*=", code, re.M):  # it made some up
        return None, "files() is there already. Call it, and don't write your own."
    with Monty() as pool, pool.checkout(limits=LIMITS) as session:
        out = CollectString()
        try:
            session.feed_run(code, external_lookup={"files": files}, print_callback=out)
        except MontyError as error:
            return None, str(error)
        return out.output.strip(), None


def run(question, tries=3):
    prompt = PROMPT.replace("MONTH", f"{date.today():%Y-%m}") + question
    messages, spent = [{"role": "user", "content": prompt}], 0
    for _ in range(tries):
        reply = litellm.completion(model=MODEL, messages=messages, temperature=0,
                                   max_tokens=500, timeout=120, num_ctx=8192)
        text, spent = reply.choices[0].message.content, spent + reply.usage.total_tokens
        block = re.search(r"```(?:python)?\n(.*?)```", text, re.S)
        code = block[1] if block else text
        answer, error = run_program(code)
        if answer:
            return answer, spent, code
        messages += [{"role": "assistant", "content": text}, {
            "role": "user", "content": f"That failed: {error or 'it printed nothing'}"}]
    return "Stopped: no program worked.", spent, code
