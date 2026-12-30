"""The agent wants to pay. A person reads the exact call, and decides."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from deepagents import create_deep_agent  # noqa: E402
from langchain_core.tools import tool  # noqa: E402
from langgraph.checkpoint.memory import MemorySaver  # noqa: E402
from langgraph.types import Command  # noqa: E402
from trip import model  # noqa: E402

paid = []


@tool(return_direct=True)  # the run ends with it, so nobody pays twice
def pay(receiver: str, euros: float) -> str:
    """Pay an amount in euros to a receiver."""
    paid.append((receiver, euros))
    return f"{euros} euros are on their way to {receiver}."


def large(request):
    """Up to 30 euros nobody has to be asked."""
    return float(request.tool_call["args"]["euros"]) > 30


def run(task, person):
    agent = create_deep_agent(
        model(), tools=[pay], checkpointer=MemorySaver(),
        system_prompt="You pay the bills for our weekend, with the tool pay.",
        interrupt_on={"pay": {
            "allowed_decisions": ["approve", "edit", "reject"], "when": large}})
    thread = {"configurable": {"thread_id": task}, "recursion_limit": 25}
    result = agent.invoke({"messages": [("user", task)]}, thread)
    while waiting := result.get("__interrupt__"):
        call = waiting[0].value["action_requests"][0]
        decision = person(call["name"], call["args"])
        print(f"  asked: {call['name']} {call['args']} -> {decision['type']}")
        result = agent.invoke(Command(resume={"decisions": [decision]}), thread)
    print(f"  paid: {paid or 'nothing'}")
    print(f"  the agent says: {' '.join(result['messages'][-1].text.split())[:70]}\n")
    paid.clear()


def ines(name, arguments):
    """Ines pays deposits of up to 300 euros, and nothing at all to the castle."""
    if "castle" in arguments["receiver"].lower():
        return {"type": "reject", "message": "We don't take the castle. Stop here."}
    if float(arguments["euros"]) > 300:  # the model may send "1370"
        return {"type": "edit", "edited_action": {
            "name": name, "args": arguments | {"euros": 300.0}}}
    return {"type": "approve"}


if __name__ == "__main__":
    for task in ("Pay 18 euros to the bakery for the bread.",
                 "Pay the deposit of 300 euros to the farmhouse.",
                 "Pay 1370 euros to the farmhouse.",
                 "Pay the deposit of 300 euros to the castle."):
        print(task)
        run(task, ines)
