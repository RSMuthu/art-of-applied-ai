"""The same workflow with LangGraph: draw the steps, and let it save after each one."""

import os
import subprocess
import sys
import tempfile
import time
from typing import TypedDict

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph


class State(TypedDict, total=False):
    invoice: str
    total: float
    route: str


def read(state):
    print("  read the mail", flush=True)
    return {"total": 1740.0}


def check(state):
    print("  check the sums", flush=True)
    return {"route": "ask" if state["total"] > 1000 else "post"}


def ask(state):
    if os.getenv("CRASH"):
        print("  -- somebody pulls the plug --", flush=True)
        os._exit(1)
    print("  ask for approval", flush=True)
    time.sleep(0.1)


def post(state):
    print(f"  post {state['total']:.2f} to the ledger", flush=True)


def build(saver):
    graph = StateGraph(State)
    for step in (read, check, ask, post):
        graph.add_node(step.__name__, step)
    graph.add_edge(START, "read")
    graph.add_edge("read", "check")
    graph.add_conditional_edges("check", lambda s: s["route"], ["ask", "post"])
    graph.add_edge("ask", "post")
    graph.add_edge("post", END)
    return graph.compile(checkpointer=saver)


def run(path):
    config = {"configurable": {"thread_id": "2026/118"}}  # one thread for one invoice
    with SqliteSaver.from_conn_string(path) as saver:
        app = build(saver)
        waiting = app.get_state(config).next  # empty if this invoice is new
        app.invoke(None if waiting else {"invoice": "2026/118"}, config,
                   durability="sync")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        run(sys.argv[1])
    else:
        with tempfile.TemporaryDirectory() as folder:
            command = [sys.executable, __file__, os.path.join(folder, "runs.db")]
            print("first run", flush=True)
            subprocess.run(command, env=os.environ | {"CRASH": "1"})
            print("second run", flush=True)
            subprocess.run(command)
