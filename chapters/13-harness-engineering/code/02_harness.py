"""A whole agent harness: a table of tools, a loop, a budget, and a trace."""

import inspect
import json
import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
import litellm  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
import drive  # noqa: E402

MODEL = os.getenv("COURSE_MODEL", "ollama_chat/llama3.1:8b")
RULES = ("You work on the drive of Kestrel Bikes with the tools you have. Look before "
         "you answer, and never guess what's in a file. When the task is done, reply "
         "with one short sentence.")


def describe(tool):
    """The model never sees the function, only its name, its docstring and its form."""
    names = list(inspect.signature(tool).parameters)
    return {"type": "function", "function": {
        "name": tool.__name__, "description": tool.__doc__, "parameters": {
            "type": "object", "properties": {n: {"type": "string"} for n in names},
            "required": names}}}


def run_tool(tools, name, arguments):
    """A mistake becomes a message, so the model can read it and do better."""
    try:
        return str(tools[name](**json.loads(arguments)))
    except Exception as error:
        return f"Error: {error}"


def agent(task, tools, rules=RULES, steps=8, tokens=30_000):
    """Ask, run what the model wants, show it the result, and ask again."""
    messages = [{"role": "system", "content": rules}, {"role": "user", "content": task}]
    trace, spent = [], 0
    for step in range(1, steps + 1):
        reply = litellm.completion(
            model=MODEL, messages=messages, tools=[describe(t) for t in tools.values()],
            temperature=0, max_tokens=400, timeout=120, num_ctx=8192)
        message, spent = reply.choices[0].message, spent + reply.usage.total_tokens
        if not message.tool_calls:
            trace.append({"step": step, "tokens": spent, "did": "answer"})
            return message.content, trace
        if spent > tokens:
            return "Stopped: the token budget is used up.", trace
        messages.append(message.model_dump(exclude_none=True))
        for call in message.tool_calls:
            name, arguments = call.function.name, call.function.arguments
            result = run_tool(tools, name, arguments)[:2000]
            trace.append({"step": step, "tokens": spent, "did": f"{name} {arguments}",
                          "result": result})
            messages.append({"role": "tool", "tool_call_id": call.id, "name": name,
                             "content": result})
    return "Stopped: too many steps.", trace


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        tools = drive.tools(drive.make(folder))
        for task in ("How many bikes did we sell in the first quarter of 2026?",
                     "Rename reports/draft-q2.md to reports/2026-q2.md."):
            text, trace = agent(task, tools)
            print(task)
            for t in trace:
                print(f"  {t['step']}  {t['tokens']:6,} tokens  {t['did'][:70]}")
            print(f"  -> {text}\n")
