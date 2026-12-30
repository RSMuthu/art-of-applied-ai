"""A tool that returns every row, and one that returns the answer and a few rows."""

import json
import os
import random

os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
import litellm  # noqa: E402

MODEL = os.getenv("COURSE_MODEL", "ollama_chat/llama3.1:8b")
QUESTION = "How many payments to Figma are there, and what's the total in euros?"
dice = random.Random(6)
PAYMENTS = [{"id": f"pay-{n}", "vendor": dice.choice(["Figma", "GitHub", "Notion"]),
             "eur": dice.randint(20, 400), "status": "paid"} for n in range(1, 201)]


def dump(vendor):
    return [p for p in PAYMENTS if p["vendor"] == vendor]


def summary(vendor, show=3):
    rows = dump(vendor)
    return {"count": len(rows), "total_eur": sum(r["eur"] for r in rows),
            "first": rows[:show], "more": "ask for one payment by its id"}


def answer(result):
    call = {"id": "1", "type": "function", "function": {
        "name": "find_payments", "arguments": '{"vendor": "Figma"}'}}
    reply = litellm.completion(
        model=MODEL, temperature=0, max_tokens=80, timeout=120, num_ctx=8192,
        messages=[{"role": "user", "content": QUESTION},
                  {"role": "assistant", "content": "", "tool_calls": [call]},
                  {"role": "tool", "tool_call_id": "1", "name": "find_payments",
                   "content": json.dumps(result)}])
    return reply.usage.prompt_tokens, " ".join(reply.choices[0].message.content.split())


if __name__ == "__main__":
    truth = summary("Figma")
    print(f"really: {truth['count']} payments, {truth['total_eur']:,} euros\n")
    for tool in (dump, summary):
        tokens, text = answer(tool("Figma"))
        print(f"{tool.__name__}: {tokens:,} prompt tokens\n  {text}")
