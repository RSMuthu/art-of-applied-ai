"""The way of a ticket: label, look up, write, check, and a person or not."""

from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt
from mcp import Client
from triage_ops import labels, release

from support_copilot import server, steps


class State(TypedDict, total=False):
    number: int
    text: str
    category: str
    urgency: str
    facts: dict
    answer: str
    source: str
    why: list
    decision: dict


def build(store, index, saver, numbers):
    """`numbers` is chapter 21's store: which version, how many tokens, how long."""

    def label(state):
        ticket = store.ticket(state["number"])
        got = labels.label(ticket["text"], ticket["sender"], numbers)
        store.change(state["number"], got["who"], "labelled",
                     category=got["category"], urgency=got["urgency"])
        return {"text": ticket["text"], "why": [] if got["who"] == "model" else
                [f"labelled by {got['who']}"], **{k: got[k] for k in
                                                  ("category", "urgency")}}

    async def look(state):
        async with Client(server.build(store, index, state["number"])) as client:
            return {"facts": await steps.look_up(state["text"], client)}

    def write(state):
        draft = steps.write(state["text"], state["facts"])
        why = state["why"] + steps.concerns(state["text"], state["facts"], draft)
        if state["category"] != "how_to" or state["urgency"] == "high":
            why.append(f"{state['category']}, {state['urgency']}")
        if not alone(store.ticket(state["number"])["sender"]):
            why.append("this customer still gets a person")
        if store.others(state["number"]):
            why.append("it names another customer")
        store.change(state["number"], "copilot", "wrote a draft", draft=draft.answer,
                     source=draft.source, why=", ".join(why),
                     status="waiting" if why else "new")  # new until it's really sent
        return {"answer": draft.answer, "source": draft.source, "why": why}

    def person(state):
        """Stops here until somebody has decided. That may take until Monday."""
        return {"decision": interrupt(state["answer"])}

    def send(state):
        choice = state.get("decision", {"who": "copilot", "answer": state["answer"]})
        done = "answered" if choice["answer"] else "closed"
        store.change(state["number"], choice["who"], done, status=done,
                     answer=choice["answer"], done=store.now())
        return {}

    graph = StateGraph(State)
    for step in (label, look, write, person, send):
        graph.add_node(step)
    for a, b in ((START, "label"), ("label", "look"), ("look", "write"),
                 ("person", "send"), ("send", END)):
        graph.add_edge(a, b)
    graph.add_conditional_edges("write", lambda s: "person" if s["why"] else "send",
                                ["person", "send"])
    return graph.compile(checkpointer=saver)


def alone(sender):
    """May the copilot answer this customer without a person? `alone` is in percent."""
    share = release.load().get("alone", 0)
    choice = {"stable": "person", "canary": "alone", "percent": share}
    return release.version_for(sender, choice) == "alone"
