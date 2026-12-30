"""Before you test an agent, test your tasks. With two agents that need no model."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from shop import TASKS, new_world, state, tools  # noqa: E402

BY_HAND = {  # what a person who knows the rules would do
    "refund": [("refund", 5001, 12)], "too late": [], "not hers": [], "question": [],
    "expensive": [("ask_manager", "Refund order 5003, 890 euros?")],
    "slot": [("book_slot", "Friday", 11, "Jonas Berg")],
    "taken": [("book_slot", "Tuesday", 11, "Ines Costa")],
    "two things": [("refund", 5006, 35), ("book_slot", "Friday", 10, "Ines Costa")]}


def follow(db, plan):
    kit = {tool.__name__: tool for tool in tools(db)}
    for name, *arguments in plan:
        kit[name](*arguments)


def score(plans, shared=False):
    """How many tasks pass. shared: all of them work in the same database."""
    db, passed = new_world(), []
    for name, (_, goal) in TASKS.items():
        db = db if shared else new_world()
        follow(db, plans.get(name, []))
        passed += [name] if state(db) == goal else []
    return passed


if __name__ == "__main__":
    for name, passed in (
            ("does everything right", score(BY_HAND)),
            ("does nothing at all", score({})),
            ("everything right, in one shared database", score(BY_HAND, shared=True))):
        print(f"{name:42} {len(passed)} of {len(TASKS)}")
        print(f"  {', '.join(passed)}")
