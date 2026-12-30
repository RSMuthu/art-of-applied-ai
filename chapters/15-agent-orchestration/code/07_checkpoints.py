"""An agent dies in the middle. The next one goes on where it stopped."""

import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from deepagents import create_deep_agent  # noqa: E402
from langchain_core.language_models import GenericFakeChatModel  # noqa: E402
from langchain_core.messages import AIMessage  # noqa: E402
from langchain_core.tools import tool  # noqa: E402
from langgraph.checkpoint.sqlite import SqliteSaver  # noqa: E402
from trip import HOUSES  # noqa: E402

THREAD = {"configurable": {"thread_id": "team-weekend"}}
LIST = ["boathouse", "farmhouse", "lake-house", "old-mill"]


@tool
def read_listing(house: str) -> str:
    """Read the listing of one house."""
    if house == "lake-house" and os.environ.pop("PLUG_PULLED", None):
        print("  reads lake-house ... and somebody pulls the plug")
        raise SystemExit
    print(f"  reads {house}")
    return (HOUSES / f"{house}.md").read_text()


class Script(GenericFakeChatModel):
    """A stand-in for the model. It looks at what's been read, and takes the next."""

    def bind_tools(self, tools, **_):
        return self

    def _generate(self, messages, *args, **more):
        done = sum(m.type == "tool" for m in messages)
        self.messages = iter([AIMessage("", tool_calls=[{
            "name": "read_listing", "args": {"house": LIST[done]}, "id": f"c{done}"}])
            if done < len(LIST) else AIMessage("I've read all four.")])
        return super()._generate(messages, *args, **more)


def start(database, message):
    """A new process would do exactly this: open the file, and ask for the thread."""
    with SqliteSaver.from_conn_string(database) as saver:
        agent = create_deep_agent(Script(messages=iter([])), tools=[read_listing],
                                  checkpointer=saver)
        try:
            print(f"  -> {agent.invoke(message, THREAD)['messages'][-1].text}")
        except SystemExit:
            saved = agent.get_state(THREAD)
            print(f"  saved: {len(saved.values['messages'])} messages, "
                  f"next step: {saved.next[0]}")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        os.environ["PLUG_PULLED"] = "yes"
        print("first start")
        start(f"{folder}/trip.db", {"messages": [("user", "Read the four listings.")]})
        print("second start, without a new message")
        start(f"{folder}/trip.db", None)
