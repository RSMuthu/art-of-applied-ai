"""Ten questions about a company. One call, one agent, or three agents?"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from crew import DOCS, ask, chat, meter, questions, right, seconds, tokens  # noqa: E402

FORM = "Answer each question in one short line that starts with its label, like Q7:"
TOOLS = [{"type": "function", "function": {
    "name": "read_document", "description": "Read one document.",
    "parameters": {"type": "object", "properties": {"name": {"type": "string"}},
                   "required": ["name"]}}}]


def agent(who, tasks, rounds=12):
    """Reads one document after the other until it answers."""
    messages = [{"role": "user", "content":
                 f"{tasks}\n\n{FORM} The answers are in these documents: "
                 f"{', '.join(DOCS)}. Read the ones that you need."}]
    for _ in range(rounds):
        message = chat(who, messages, tools=TOOLS)
        messages.append(message.model_dump())
        if not message.tool_calls:
            return message.content
        for call in message.tool_calls:
            name = json.loads(call.function.arguments).get("name")
            messages.append({"role": "tool", "tool_call_id": call.id, "content":
                             DOCS.get(name, f"There's no document {name}.")})
    return ""


if __name__ == "__main__":
    print(f"{'':28} right   calls   tokens   one by one   at the same time")
    for name, team in (("one call with everything", None), ("one agent", [""]),
                       ("three agents", ["money", "law", "people"])):
        meter.clear()
        if team is None:
            answers = [ask("0", "\n\n".join(DOCS.values()) + "\n\n" + questions()
                           + "\n\n" + FORM)]
        else:
            answers = [agent(str(i), questions(area)) for i, area in enumerate(team)]
        longest = max(seconds(str(i)) for i in range(len(answers)))
        print(f"{name:28} {len(right(chr(10).join(answers))):2} of 10 {len(meter):5} "
              f"{tokens():8,} {seconds():10.0f} s {longest:14.0f} s", flush=True)
