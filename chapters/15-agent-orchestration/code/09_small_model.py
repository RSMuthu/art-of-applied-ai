"""The same deep agent in four sizes. How much does an 8B model get done?"""

import re
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from trip import HOUSES, model, tokens  # noqa: E402

from deepagents import (  # noqa: E402
    FilesystemMiddleware, GeneralPurposeSubagentProfile, HarnessProfile,
    create_deep_agent, register_harness_profile)
from deepagents.backends import FilesystemBackend  # noqa: E402

PROMPT = "You help Ines to choose a holiday home. The answers are in the listings."
FILES = " The listings: " + ", ".join(f"/{p.name}" for p in sorted(HOUSES.glob("*.md")))
TASKS = [  # the task, and what has to be in the answer, or in a new file
    ("How many people can sleep in the lighthouse?", ["8|eight"]),
    ("How far is the lake house from the station?", ["2 k|two k"]),
    ("Which bird lives in the park of the castle?", ["peacock"]),
    ("What does the final cleaning of the farmhouse cost?", ["120"]),
    ("When does the season of the mountain hut begin?", ["19"]),
    ("Write the price of the old mill and the number of people who can sleep there "
     "into the file /old-mill-short.md.", ["1,420|1420", "13|thirteen"]),
]


def build(folder, small, files):
    backend = FilesystemBackend(root_dir=folder, virtual_mode=True)
    three = FilesystemMiddleware(backend=backend,
                                 tools=["ls", "read_file", "write_file"])
    register_harness_profile("ollama", HarnessProfile(
        general_purpose_subagent=GeneralPurposeSubagentProfile(enabled=not small)))
    return create_deep_agent(model(), system_prompt=PROMPT + FILES * files,
                             backend=backend, middleware=[three] if small else [])


def solve(task, needed, small, files):
    """Is it right, how many tokens did it cost, and how long was the first prompt?"""
    with tempfile.TemporaryDirectory() as folder:
        shutil.copytree(HOUSES, folder, dirs_exist_ok=True)
        steps = []
        try:
            for step in build(folder, small, files).stream(
                    {"messages": [("user", task)]}, {"recursion_limit": 25},
                    stream_mode="values"):
                steps = step["messages"]
        except Exception as error:  # it went round in circles
            print(f"    {type(error).__name__}: {task}", file=sys.stderr)
        new = Path(folder) / "old-mill-short.md"
        text = steps[-1].text if "/old-mill-short" not in task else (
            new.read_text() if new.exists() else "")
        first = next(m for m in steps if getattr(m, "usage_metadata", None))
        return (all(re.search(word, text.lower()) for word in needed), tokens(steps),
                first.usage_metadata["input_tokens"])


if __name__ == "__main__":
    print(f"{'the agent has ...':30} first prompt    solved    tokens")
    for name, small, files in (("all 8 tools", False, False),
                               ("3 tools", True, False),
                               ("8 tools and a list of files", False, True),
                               ("3 tools and a list of files", True, True)):
        results = [solve(*task, small, files) for task in TASKS]
        solved, spent, first = zip(*results)
        print(f"{name:30} {first[0]:12,} {sum(solved):4} of {len(TASKS)} "
              f"{sum(spent):9,}", flush=True)
