"""Check what the schema can't, and send the error back to the model."""

import os
import re
import sys
from datetime import date, timedelta
from pathlib import Path
from typing import Literal

os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
import litellm  # noqa: E402
from pydantic import BaseModel, ValidationError, ValidationInfo, field_validator  # noqa

sys.path.insert(0, str(Path(__file__).parent))
from receipts import RECEIPTS  # noqa: E402

MODEL = os.getenv("COURSE_MODEL", "ollama_chat/llama3.1:8b")
SUBMITTED = date(2026, 6, 30)  # when these receipts were handed in
PROMPT = """Extract the expense from the receipt.
total is a number: what was paid in the end. date is YYYY-MM-DD.
category is travel, meals, software, office or other.

Receipt:
"""


def numbers(text):
    """Every amount on the receipt, whether it says 1,240.00 or 1.240,00."""
    found = re.findall(r"\d[\d.,]*\d|\d", text)
    return {float(re.sub(r"[.,](?=\d{3})", "", n).replace(",", ".")) for n in found
            if re.fullmatch(r"\d{1,3}([.,]?\d{3})*([.,]\d{1,2})?", n)}


class Expense(BaseModel):
    vendor: str
    total: float
    currency: Literal["EUR", "USD", "GBP"]
    date: date
    category: Literal["travel", "meals", "software", "office", "other"]

    @field_validator("total")
    @classmethod
    def is_on_the_receipt(cls, total, info: ValidationInfo):
        if total not in (known := numbers(info.context["receipt"])):
            raise ValueError(f"{total} isn't on the receipt, only {sorted(known)}")
        return total

    @field_validator("date")
    @classmethod
    def is_from_the_last_year(cls, day):
        if not SUBMITTED - timedelta(days=365) <= day <= SUBMITTED:
            raise ValueError(f"{day} isn't in the year before {SUBMITTED}. "
                             "Look at the order of day and month.")
        return day


def extract(receipt, tries=3):
    messages = [{"role": "user", "content": PROMPT + receipt}]
    log = []
    for _ in range(tries):
        reply = litellm.completion(model=MODEL, messages=messages, temperature=0,
                                   max_tokens=300, timeout=120, response_format=Expense)
        text = reply.choices[0].message.content
        try:
            context = {"receipt": receipt}
            return Expense.model_validate_json(text, context=context), log
        except ValidationError as e:
            problems = "; ".join(f"{x['loc'][0]}: {x['msg']}" for x in e.errors())
            log.append(problems)
            messages += [{"role": "assistant", "content": text},
                         {"role": "user", "content": f"{problems}\nCorrect the JSON."}]
    return None, log  # a person has to look at this one


if __name__ == "__main__":
    right = 0
    for receipt, (vendor, total, currency, day, category) in RECEIPTS:
        got, log = extract(receipt)
        ok = got and (got.total, got.currency, str(got.date)) == (total, currency, day)
        right += bool(ok)
        if log or not ok:
            print(vendor)
            for problem in log:
                print("   sent back:", problem)
            print("   result:   ", got and (got.total, str(got.date)), ok and "ok")
    print(f"\n{right} of {len(RECEIPTS)} have the right total, currency and date")
