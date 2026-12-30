"""The harness by hand: a loop, a budget, a lock, and a trace without secrets."""

import inspect
import json
import os
import re

os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
import litellm  # noqa: E402

from guarded_agent.drive import TOOLS, inside  # noqa: E402

MODEL = os.getenv("COURSE_MODEL", "ollama_chat/llama3.1:8b")
RULES = ("You work on the drive of Kestrel Bikes with the tools you have. Look before "
         "you answer, and never guess what's in a file. When the task is done, reply "
         "with one short sentence.")
SECRET = re.compile(r"\b(?:kes|sk|ghp)[-_][\w-]{12,}")


def describe(tool):
    names = list(inspect.signature(tool).parameters)
    return {"type": "function", "function": {
        "name": tool.__name__, "description": tool.__doc__, "parameters": {
            "type": "object", "properties": {n: {"type": "string"} for n in names},
            "required": names}}}


def needs_person(name, arguments):
    """Deleting always does, and writing over something that's there."""
    return name == "delete_file" or (
        name == "write_file" and inside(arguments.get("path", "")).exists())


def run_tool(name, arguments, ask_person):
    try:
        if name not in TOOLS:
            raise KeyError(f"there's no tool {name}")
        if needs_person(name, arguments) and not ask_person(name, arguments):
            raise PermissionError("a person said no, so don't try it again")
        result = str(TOOLS[name](**arguments))
    except Exception as error:
        result = f"Error: {error}"
    return SECRET.sub("[secret]", result)[:4000]


def run(task, ask_person, steps=8, tokens=30_000):
    messages = [{"role": "system", "content": RULES}, {"role": "user", "content": task}]
    trace, spent = [], 0
    for step in range(1, steps + 1):
        reply = litellm.completion(
            model=MODEL, messages=messages, temperature=0, max_tokens=400, timeout=120,
            tools=[describe(t) for t in TOOLS.values()], num_ctx=8192)
        message, spent = reply.choices[0].message, spent + reply.usage.total_tokens
        if not message.tool_calls:
            return message.content, spent, trace
        if spent > tokens:
            return "Stopped: the token budget is used up.", spent, trace
        messages.append(message.model_dump(exclude_none=True))
        for call in message.tool_calls:
            arguments = json.loads(call.function.arguments)
            result = run_tool(call.function.name, arguments, ask_person)
            trace.append(f"{step}  {call.function.name}  {len(result)} characters")
            messages.append({"role": "tool", "tool_call_id": call.id,
                             "name": call.function.name, "content": result})
    return "Stopped: too many steps.", spent, trace
