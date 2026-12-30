"""One tool call at a time, or one short program? Six questions about 24 files."""

import re
import sys
from importlib import import_module
from pathlib import Path

from pydantic_monty import CollectString, Monty, MontyError

sys.path.insert(0, str(Path(__file__).parent))
harness = import_module("02_harness")

FOLDERS = {"contracts": 9, "exports": 31, "photos": 58, "reports": 4}  # MB, roughly
LIMITS = {"max_feed_duration_secs": 1.0, "max_memory": 20_000_000,
          "max_suspensions": 100}


def files():
    """24 files. The numbers look random, and they're the same every time."""
    for n, (folder, size) in enumerate(FOLDERS.items()):
        for i in range(6):
            yield {"path": f"{folder}/file-{i + 1}.dat", "folder": folder,
                   "mb": size + (7 * i + 5 * n) % 11, "month": 1 + (5 * i + n) % 12}


FILES = {f["path"]: f for f in files()}


def list_paths(folder: str) -> list:
    """List the paths in one folder: contracts, exports, photos or reports."""
    return [p for p, f in FILES.items() if f["folder"] == folder.strip("/")]


def file_info(path: str) -> dict:
    """The size in MB and the month (1 to 12) of one file."""
    return {key: FILES[path][key] for key in ("mb", "month")}


def total(rows):
    return str(sum(f["mb"] for f in rows))


ALL = list(FILES.values())
QUESTIONS = [
    ("How many MB are in the folder exports in total?",
     total(f for f in ALL if f["folder"] == "exports")),
    ("What's the total size in MB of all files in all four folders?", total(ALL)),
    ("What's the path of the largest file in the folder contracts?",
     max((f["mb"], f["path"]) for f in ALL if f["folder"] == "contracts")[1]),
    ("How many files in all four folders are from month 6 or later?",
     str(sum(f["month"] >= 6 for f in ALL))),
    ("How many MB are in photos and reports together?",
     total(f for f in ALL if f["folder"] in ("photos", "reports"))),
    ("How many files in the folder photos are larger than 60 MB?",
     str(sum(f["folder"] == "photos" and f["mb"] > 60 for f in ALL))),
]
PROGRAM = """Write a short Python program that answers the question. These functions exist:

list_paths(folder: str) -> list[str]
    The paths in one folder: contracts, exports, photos or reports.
file_info(path: str) -> dict
    For example {"mb": 12, "month": 3}

Use only these functions and plain Python, without imports. Print the answer at the
end. Reply with one ```python block and nothing else.

Question: """


def run(code):
    """A fresh interpreter for each program. It can call two functions, nothing else."""
    with Monty() as pool, pool.checkout(limits=LIMITS) as session:
        out = CollectString()
        try:
            session.feed_run(code, print_callback=out, external_lookup={
                "list_paths": list_paths, "file_info": file_info})
        except MontyError as error:
            return None, str(error)
        return out.output.strip(), None


def by_program(question, tries=2):
    """An error goes back to the model once, like a failed test to a programmer."""
    messages, spent = [{"role": "user", "content": PROGRAM + question}], 0
    for calls in range(1, tries + 1):
        reply = harness.litellm.completion(model=harness.MODEL, messages=messages,
                                           temperature=0, max_tokens=400, num_ctx=8192)
        text, spent = reply.choices[0].message.content, spent + reply.usage.total_tokens
        block = re.search(r"```(?:python)?\n(.*?)```", text, re.S)
        code = block[1] if block else text
        answer, error = run(code)
        if answer:
            break
        messages += [{"role": "assistant", "content": text}, {
            "role": "user", "content": f"That failed: {error or 'it printed nothing'}"}]
    return answer or "", calls, spent, code


def by_tools(question):
    tools = {"list_paths": list_paths, "file_info": file_info}
    text, trace = harness.agent(question, tools, steps=30, rules=(
        "Answer the question about our files with the tools. Never guess."))
    return text or "", trace[-1]["step"], trace[-1]["tokens"], ""


if __name__ == "__main__":
    for name, way in (("one tool call at a time", by_tools), ("a program", by_program)):
        right = calls = tokens = 0
        for question, fact in QUESTIONS:
            text, n, spent, code = way(question)
            right += bool(re.search(rf"(?<![\w.]){re.escape(fact)}(?![\w])", text))
            calls, tokens = calls + n, tokens + spent
        print(f"{name:24} {right} of {len(QUESTIONS)} right, {calls:3} model calls, "
              f"{tokens:6,} tokens", flush=True)
    print(f"\nthe last program:\n{code}")
