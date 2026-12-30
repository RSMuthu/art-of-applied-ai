"""JSON that stops in the middle, and the one field that says so."""

import json
import os

os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
import litellm  # noqa: E402
from pydantic import BaseModel  # noqa: E402

MODEL = os.getenv("COURSE_MODEL", "ollama_chat/llama3.1:8b")
LINES = "\n".join(f"{n} x item {n}, {n}.50 EUR" for n in range(1, 13))


class Item(BaseModel):
    name: str
    quantity: int
    price: float


class Receipt(BaseModel):
    items: list[Item]


def extract(max_tokens):
    reply = litellm.completion(
        model=MODEL, temperature=0, max_tokens=max_tokens, timeout=120,
        response_format=Receipt,
        messages=[{"role": "user", "content": f"List every item as JSON.\n\n{LINES}"}])
    return reply.choices[0], reply.usage.completion_tokens


if __name__ == "__main__":
    for limit in (150, 1000):
        choice, used = extract(limit)
        print(f"max_tokens={limit}: used {used}, finish_reason={choice.finish_reason}")
        try:
            print("  items:", len(json.loads(choice.message.content)["items"]))
        except json.JSONDecodeError as e:
            print("  JSONDecodeError:", e)
            print("  ends with:", choice.message.content[-40:].replace("\n", " "))
