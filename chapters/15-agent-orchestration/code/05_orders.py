"""The boss (main agent) sends a reader (subagent) into the listings. We watch both."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from deepagents import create_deep_agent  # noqa: E402
from deepagents.backends import FilesystemBackend  # noqa: E402
from trip import HOUSES, model  # noqa: E402

READER = {
    "name": "reader",
    "description": "Reads one listing and answers one question about it. Give it the "
                   "path of the listing and the whole question.",
    "system_prompt": "Read the listing with read_file. Then answer the question in one "
                     "or two sentences, with the numbers from the listing.",
}
SAY_SO = " If you can't open the file, say so and stop."
SEND = ("You don't read them yourself. Use the tool task with the subagent_type "
        "reader, once for each listing.")
EXAMPLE = (' For example: task(description="Read /castle.md. How many people can sleep '
           'there, and what does the weekend cost?", subagent_type="reader")')
QUESTION = ("How many people can sleep in the lighthouse and in the farmhouse, and "
            "what does a weekend cost?")


def steps(agent):
    """Every message as it comes: who wrote it, and what's in it."""
    for path, update in agent.stream({"messages": [("user", QUESTION)]}, subgraphs=True,
                                     config={"recursion_limit": 40}):
        for change in update.values():
            messages = (change or {}).get("messages", [])
            for message in getattr(messages, "value", messages):
                if message.type in ("ai", "tool"):
                    yield "  reader" if path else "boss", message


def run(name, hint, subagents=()):
    agent = create_deep_agent(
        model(), subagents=list(subagents),
        backend=FilesystemBackend(root_dir=HOUSES, virtual_mode=True),
        system_prompt="You help Ines to choose a holiday home. There's a listing for "
                      f"each house, such as /castle.md. {hint}")
    print(f"--- {name}")
    spent, seen = 0, set()
    for who, message in steps(agent):
        calls = [f"{call['name']}: {' '.join(map(str, call['args'].values()))}"
                 for call in getattr(message, "tool_calls", None) or []]
        for line in calls or [message.text]:
            line = f"{who} {'<-' if message.type == 'tool' else '->'} {line}"
            if line not in seen:  # a small model likes to do things twice
                print(line.replace("\n", " ")[:88])
            seen.add(line)
        if message.type == "ai":
            spent += message.usage_metadata["total_tokens"]
    print(f"everybody together: {spent:,} tokens\n", flush=True)


if __name__ == "__main__":
    run("the boss reads", "Read the listings with read_file.")
    run("a reader reads", SEND, [READER])
    run("a reader reads, and may say no", SEND, [READER | {
        "system_prompt": READER["system_prompt"] + SAY_SO}])
    run("a reader reads, and the boss has seen a good order", SEND + EXAMPLE, [READER])
