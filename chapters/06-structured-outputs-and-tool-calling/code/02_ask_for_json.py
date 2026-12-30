"""Three ways to get JSON: say please, switch on JSON mode, or send a schema."""

import json
import os
import sys
from datetime import date
from pathlib import Path
from typing import Literal

os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
import litellm  # noqa: E402
from pydantic import BaseModel  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
from receipts import CATEGORIES, RECEIPTS  # noqa: E402

MODEL = os.getenv("COURSE_MODEL", "ollama_chat/llama3.1:8b")
KEYS = ["vendor", "total", "currency", "date", "category"]
PROMPT = f"""Extract the expense from the receipt.
Reply with JSON with the keys {", ".join(KEYS)}.
total is a number, date is YYYY-MM-DD, category is one of {", ".join(CATEGORIES)}.

Receipt:
"""


class Expense(BaseModel):
    vendor: str
    total: float
    currency: Literal["EUR", "USD", "GBP"]
    date: date
    category: Literal["travel", "meals", "software", "office", "other"]


def ask(receipt, response_format=None, prompt=PROMPT):
    reply = litellm.completion(
        model=MODEL, temperature=0, max_tokens=300, timeout=120,
        response_format=response_format,
        messages=[{"role": "user", "content": prompt + receipt}])
    return reply.choices[0].message.content


def check(text, truth):
    """Is it JSON? Does it have the right shape? Is it true?"""
    try:
        json.loads(text)
    except json.JSONDecodeError:
        return 0, 0, 0
    try:
        got = Expense.model_validate_json(text, strict=True)
    except ValueError:
        return 1, 0, 0
    facts = (got.total, got.currency, str(got.date), got.category)
    return 1, 1, facts == truth[1:]  # a vendor has more than one good name


if __name__ == "__main__":
    print(f"of {len(RECEIPTS)} receipts     is JSON   right shape   all true")
    bare = "Extract the expense from the receipt.\n\nReceipt:\n"
    for name, how, prompt in (("say please", None, PROMPT),
                              ("JSON mode", {"type": "json_object"}, PROMPT),
                              ("a schema", Expense, PROMPT),
                              ("only a schema", Expense, bare)):
        answers = [ask(receipt, how, prompt) for receipt, _ in RECEIPTS]
        scores = [check(a, truth) for a, (_, truth) in zip(answers, RECEIPTS)]
        json_ok, shape_ok, true = (sum(column) for column in zip(*scores))
        print(f"{name:14} {json_ok:10} {shape_ok:13} {true:10}", flush=True)
        if name in ("say please", "only a schema"):
            print(f"  first answer: {' '.join(answers[0].split())[:118]}")
