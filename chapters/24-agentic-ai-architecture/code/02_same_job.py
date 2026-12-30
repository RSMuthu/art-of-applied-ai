"""Twelve mails to a shop. A workflow and an agent do the same job."""

import json
import os
import time
from typing import Literal

os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
import litellm  # noqa: E402
from pydantic import BaseModel  # noqa: E402

MODEL = os.getenv("COURSE_MODEL", "ollama_chat/llama3.1:8b")
ORDERS = {"4711": "arrives on Thursday", "4820": "delivered on Monday",
          "4903": "still in our warehouse", "5015": "delivered last Friday"}
MAILS = [  # the mail, and what should happen
    ("Hi, where's my order 4711? I need it for the weekend.", ("status", "4711")),
    ("The helmet from order 4820 is too small. I'd like to return it.",
     ("return", "4820")),
    ("Has 4903 been sent yet?", ("status", "4903")),
    ("Can you sponsor our cycling club next year?", ("person", "")),
    ("Please take back the gloves, order 5015, they have a hole.", ("return", "5015")),
    ("Your driver broke my flowerpot. Who pays for it?", ("person", "")),
    ("Order no. 4711 - any news???", ("status", "4711")),
    ("I'm sending 4820 back, it's the wrong colour. What do I do?",
     ("return", "4820")),
    ("I paid twice for the same thing!", ("person", "")),
    ("When will I get my parcel? The number is 4903.", ("status", "4903")),
    ("Do you also repair bikes that I bought somewhere else?", ("person", "")),
    ("5015 has arrived, but I don't want it any more.", ("return", "5015"))]
JOB = "You answer customers of a bike shop."
meter = []


def call(messages, **more):
    local = {"num_ctx": 8192} if MODEL.startswith("ollama") else {}
    reply = litellm.completion(model=MODEL, messages=messages, temperature=0,
                               max_tokens=200, timeout=300, **local, **more)
    meter.append(reply.usage.total_tokens)
    return reply.choices[0].message


class Mail(BaseModel):
    wants: Literal["to know where the order is", "to send something back",
                   "something else"]
    order: str


def workflow(mail):
    """The model reads. Code does the rest."""
    form = Mail.model_validate_json(call(
        [{"role": "user", "content": f"{JOB}\n\nMail: {mail}\n\nWhat does the customer "
          "want? If there's no order number, leave it empty."}],
        response_format=Mail).content)
    if form.order not in ORDERS or form.wants == "something else":
        return ("person", "")
    return ("status" if "where" in form.wants else "return", form.order)


def tool(name, what, argument):
    return {"type": "function", "function": {
        "name": name, "description": what, "parameters": {
            "type": "object", "required": [argument],
            "properties": {argument: {"type": "string"}}}}}


TOOLS = [tool("status", "Look up where an order is.", "order"),
         tool("return", "Start the return of an order. Can't be undone.", "order"),
         tool("person", "Hand the mail to a person in the office.", "reason")]


def agent(mail, rounds=5):
    """The model decides what happens, and when it's finished."""
    messages, done = [{"role": "system", "content": f"{JOB} Use the tools. Hand over "
                       "to a person what the other tools can't solve."},
                      {"role": "user", "content": mail}], []
    for _ in range(rounds):
        message = call(messages, tools=TOOLS)
        messages.append(message.model_dump())
        if not message.tool_calls:
            break
        for c in message.tool_calls:
            order = str(json.loads(c.function.arguments).get("order", ""))
            done.append((c.function.name, order))
            messages.append({"role": "tool", "tool_call_id": c.id, "content":
                             ORDERS.get(order, "OK") if order else "OK"})
    return done[0] if len(set(done)) == 1 else tuple(done)


if __name__ == "__main__":
    print(f"{'':10} right      calls   tokens   seconds")
    mistakes = []
    for way in (workflow, agent):
        meter.clear()
        start = time.perf_counter()
        results = [way(mail) for mail, _ in MAILS]
        good = [r == wanted for r, (_, wanted) in zip(results, MAILS)]
        print(f"{way.__name__:10} {sum(good):2} of {len(MAILS)} {len(meter):7} "
              f"{sum(meter):8,} {time.perf_counter() - start:9.0f}", flush=True)
        mistakes += [f"{way.__name__}: {mail}\n  {result}" for (mail, _), result, g in
                     zip(MAILS, results, good) if not g]
    print("", *mistakes[:6], sep="\n")
