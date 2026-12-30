"""Stop the workflow for a person, for as long as it takes, and go on from there."""

import os
import tempfile
from typing import TypedDict

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt


class State(TypedDict, total=False):
    invoice: str
    total: float
    approved_by: str


def approve(state):
    if state["total"] <= 1000:
        return {"approved_by": "the rule for small amounts"}
    decision = interrupt({"question": "Pay this?", **state})  # stops here
    return {"approved_by": decision["who"] if decision["ok"] else ""}


def post(state):
    print(f"    posted {state['total']:,.2f}, approved by {state['approved_by']}")


def build(saver):
    graph = StateGraph(State)
    graph.add_node("approve", approve)
    graph.add_node("post", post)
    graph.add_edge(START, "approve")
    graph.add_conditional_edges(
        "approve", lambda s: "post" if s["approved_by"] else END, ["post", END])
    return graph.compile(checkpointer=saver)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        path = os.path.join(folder, "runs.db")

        def go(number, what):
            """Every call opens the file again, as a new process would."""
            print(f"{number}:")
            with SqliteSaver.from_conn_string(path) as saver:
                result = build(saver).invoke(
                    what, {"configurable": {"thread_id": number}})
            for stop in result.get("__interrupt__", ()):
                print(f"    waiting for a person: {stop.value}")
            if result.get("approved_by") == "":
                print("    rejected, nothing is posted")

        go("CR-77", {"invoice": "CR-77", "total": 108.48})
        go("MZ-311", {"invoice": "MZ-311", "total": 59040.0})
        go("XX-1", {"invoice": "XX-1", "total": 8900.0})
        print("-- two days later --")
        go("MZ-311", Command(resume={"ok": True, "who": "Camille"}))
        go("XX-1", Command(resume={"ok": False, "who": "Camille"}))
