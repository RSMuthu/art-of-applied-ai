"""The tool-call loop: the model proposes a call, and this code decides and runs it."""

import json
import os

os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
import litellm  # noqa: E402

MODEL = os.getenv("COURSE_MODEL", "ollama_chat/llama3.1:8b")
TO_EUR = {"EUR": 1.0, "USD": 0.9, "GBP": 1.15}  # made-up rates, so results repeat
LIMITS = {"travel": 500, "meals": 60, "software": 200, "office": 100, "other": 50}


def convert_to_eur(amount: float, currency: str) -> dict:
    return {"eur": round(float(amount) * TO_EUR[currency], 2)}


def check_policy(category: str, eur: float) -> dict:
    limit = LIMITS[category]
    return {"allowed": float(eur) <= limit, "limit_eur": limit}


TOOLS = {"convert_to_eur": convert_to_eur, "check_policy": check_policy}


def describe(name, text, **properties):
    return {"type": "function", "function": {
        "name": name, "description": text,
        "parameters": {"type": "object", "properties": properties,
                       "required": list(properties)}}}


SCHEMAS = [
    describe("convert_to_eur", "Convert an amount of money to euros.",
             amount={"type": "number"},
             currency={"type": "string", "enum": list(TO_EUR)}),
    describe("check_policy", "Check an amount in euros against the company limit.",
             category={"type": "string", "enum": list(LIMITS)},
             eur={"type": "number", "description": "The amount in euros"}),
]


def run(call, tools=TOOLS):
    """Never trust a call: unknown names and bad arguments become a message."""
    try:
        return tools[call.function.name](**json.loads(call.function.arguments))
    except (KeyError, TypeError, ValueError) as e:
        return {"error": f"{type(e).__name__}: {e}"}


def answer(question, max_steps=5):
    messages = [{"role": "user", "content": question}]
    for step in range(1, max_steps + 1):
        reply = litellm.completion(model=MODEL, messages=messages, tools=SCHEMAS,
                                   temperature=0, max_tokens=300, timeout=120)
        message = reply.choices[0].message
        if not message.tool_calls:
            return message.content
        messages.append(message.model_dump(exclude_none=True))
        for call in message.tool_calls:
            result = run(call)
            print(f"  step {step}: {call.function.name}({call.function.arguments})"
                  f" -> {json.dumps(result)}")
            messages.append({"role": "tool", "tool_call_id": call.id,
                             "name": call.function.name, "content": json.dumps(result)})
    return "Stopped: too many steps."


if __name__ == "__main__":
    for question in ("How much is 45 US dollars in euros?",
                     "A team lunch cost 58 GBP. Convert it to euros, then check it "
                     "against the policy for meals. Is it allowed?"):
        print(question)
        print("  answer:", " ".join(answer(question).split()), "\n")
