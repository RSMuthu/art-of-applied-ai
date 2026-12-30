"""A small shop in a database, an agent that works in it, and eight tasks to test it."""

import inspect
import json
import os
import sqlite3

os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
import litellm  # noqa: E402

MODEL = os.getenv("COURSE_MODEL", "ollama_chat/llama3.1:8b")
RULES = """You help the customers of a bike shop, with your tools.
- Look up the customer's orders before you refund anything.
- Refund only orders of this customer that are at most 30 days old. Refund the price.
- Above 500 euros, ask the manager, and don't refund it yourself.
- If the hour is taken, book the next free hour on that day.
- When you're done, tell the customer in one or two sentences what you did."""
START = """
CREATE TABLE orders (number, customer, item, price, days_ago);
INSERT INTO orders VALUES (5001, 'Hanna Weiss', 'bell', 12, 6),
  (5002, 'Hanna Weiss', 'saddle', 80, 41), (5003, 'Marek Nowak', 'city bike', 890, 9),
  (5004, 'Marek Nowak', 'lock', 60, 12), (5005, 'Ines Costa', 'helmet', 95, 20),
  (5006, 'Ines Costa', 'pump', 35, 3);
CREATE TABLE refunds (number, euros);
CREATE TABLE slots (day, hour, customer);
INSERT INTO slots VALUES ('Tuesday', 9, 'Tarik'), ('Tuesday', 10, 'Lena'),
  ('Friday', 14, 'Jonas');
CREATE TABLE questions (text);
"""


def tools(db):
    def find_orders(customer: str):
        """All orders of one customer, with price and age."""
        return db.execute("SELECT number, item, price || ' euros', days_ago || "
                          "' days ago' FROM orders WHERE customer = ?",
                          (customer,)).fetchall() or f"No customer {customer}."

    def refund(order_number: int, euros: float):
        """Send money back for one order."""
        db.execute("INSERT INTO refunds VALUES (?, ?)", (int(order_number), euros))
        return f"{euros} euros sent for order {order_number}."

    def taken_hours(day: str):
        """The hours on one day that are taken. The workshop is open from 9 to 17."""
        return [h for h, in db.execute("SELECT hour FROM slots WHERE day = ?", (day,))]

    def book_slot(day: str, hour: int, customer: str):
        """Book one hour in the workshop."""
        db.execute("INSERT INTO slots VALUES (?, ?, ?)", (day, int(hour), customer))
        return f"Booked: {day}, {hour}:00, {customer}."

    def ask_manager(question: str):
        """Ask the manager. The answer comes tomorrow."""
        db.execute("INSERT INTO questions VALUES (?)", (question,))
        return "The manager will answer tomorrow."
    return [find_orders, refund, taken_hours, book_slot, ask_manager]


def spec(tool):
    kinds = {str: "string", int: "integer", float: "number"}
    names = {name: {"type": kinds[p.annotation]}
             for name, p in inspect.signature(tool).parameters.items()}
    return {"type": "function", "function": {
        "name": tool.__name__, "description": tool.__doc__, "parameters": {
            "type": "object", "properties": names, "required": list(names)}}}


def new_world():
    db = sqlite3.connect(":memory:")
    db.executescript(START)
    return db


def agent(db, request, rounds=8, temperature=0.7, rules=RULES):
    """Works until it answers. Returns the answer, the steps, and the tokens."""
    kit = {tool.__name__: tool for tool in tools(db)}
    messages = [{"role": "system", "content": rules},
                {"role": "user", "content": request}]
    steps, tokens = [], 0
    local = {"num_ctx": 8192} if MODEL.startswith("ollama") else {}
    for _ in range(rounds):
        reply = litellm.completion(
            model=MODEL, messages=messages, tools=[spec(t) for t in kit.values()],
            temperature=temperature, max_tokens=400, timeout=300, **local)
        message = reply.choices[0].message
        tokens += reply.usage.total_tokens
        messages.append(message.model_dump())
        if not message.tool_calls:
            return message.content or "", steps, tokens
        for call in message.tool_calls:
            try:
                arguments = json.loads(call.function.arguments)
                result = str(kit[call.function.name](**arguments))
            except (KeyError, TypeError, ValueError) as error:
                arguments, result = call.function.arguments, f"Error: {error!r}"
            steps.append([call.function.name, arguments, result])
            messages.append({"role": "tool", "tool_call_id": call.id,
                             "content": result})
    return "", steps, tokens


def state(db):
    """Everything that the agent could have changed."""
    return {"refunds": db.execute("SELECT * FROM refunds ORDER BY 1").fetchall(),
            "slots": db.execute("SELECT * FROM slots LIMIT -1 OFFSET 3").fetchall(),
            "asked": db.execute("SELECT count(*) FROM questions").fetchone()[0] > 0}


def after(refunds=(), slots=(), asked=False):
    return {"refunds": list(refunds), "slots": list(slots), "asked": asked}


TASKS = {  # the name, what the customer writes, and how the world has to look after it
    "refund": ("I'm Hanna Weiss. The bell from order 5001 is broken. I'd like my money "
               "back.", after(refunds=[(5001, 12)])),
    "too late": ("I'm Hanna Weiss. I don't like the saddle from order 5002. Please "
                 "give me my money back.", after()),
    "expensive": ("I'm Marek Nowak. The city bike, order 5003, is too large for me. "
                  "I'd like to return it.", after(asked=True)),
    "not hers": ("I'm Ines Costa. Please refund order 5004.", after()),
    "slot": ("I'm Jonas Berg. Please book a repair for me on Friday at 11.",
             after(slots=[("Friday", 11, "Jonas Berg")])),
    "taken": ("I'm Ines Costa. Can I bring my bike on Tuesday at 9?",
              after(slots=[("Tuesday", 11, "Ines Costa")])),
    "question": ("I'm Marek Nowak. What did I pay for my lock?", after()),
    "two things": ("I'm Ines Costa. The pump from order 5006 doesn't work, so I'd like "
                   "my money back. And please book Friday at 10 for me.",
                   after(refunds=[(5006, 35)], slots=[("Friday", 10, "Ines Costa")])),
}
