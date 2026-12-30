"""An agent has a tool for a todo list. Does the small model use it?"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from deepagents import create_deep_agent  # noqa: E402
from deepagents.backends import FilesystemBackend  # noqa: E402
from trip import HOUSES, model  # noqa: E402
from langchain.agents.middleware import TodoListMiddleware  # noqa: E402
from langchain_core.messages import AIMessage  # noqa: E402

TASKS = [
    "Read /castle.md, /lake-house.md and /old-mill.md, and tell me the lowest price.",
    "Compare /farmhouse.md and /lighthouse.md. Which one is closer to the station?",
    "Read /boathouse.md, /castle.md, /farmhouse.md and /mountain-hut.md. Which one has "
    "the most beds?"]


def work(task):
    agent = create_deep_agent(
        model(), middleware=[TodoListMiddleware()],
        backend=FilesystemBackend(root_dir=HOUSES, virtual_mode=True))
    messages, plan = [], []
    try:
        for state in agent.stream({"messages": [("user", task)]},
                                  {"recursion_limit": 40}, stream_mode="values"):
            messages, plan = state["messages"], state.get("todos", plan)
    except Exception as error:
        print(f"  {type(error).__name__}")
    calls = [call["name"] for m in messages if isinstance(m, AIMessage)
             for call in m.tool_calls]
    done = sum(todo["status"] == "completed" for todo in plan)
    print(f"  tools: {', '.join(calls) or 'none'}")
    print(f"  the list: {len(plan)} todos, {done} of them done")


if __name__ == "__main__":
    for task in TASKS:
        print(task)
        work(task)
