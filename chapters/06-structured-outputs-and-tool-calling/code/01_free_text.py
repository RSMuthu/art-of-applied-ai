"""Ask for an amount in prose, and fish it out with a regular expression."""

import os
import re
import sys
from pathlib import Path

os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
import litellm  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
from receipts import RECEIPTS  # noqa: E402

MODEL = os.getenv("COURSE_MODEL", "ollama_chat/llama3.1:8b")


def ask(receipt):
    reply = litellm.completion(
        model=MODEL, temperature=0, max_tokens=200, timeout=120,
        messages=[{"role": "user", "content":
                   f"What was paid in total, when, and to whom?\n\n{receipt}"}])
    return reply.choices[0].message.content


def parse_amount(text):
    """A currency sign, then a number. It works for $45.00."""
    found = re.search(r"[€$£] ?(\d+\.\d\d)", text)
    return float(found[1]) if found else None


if __name__ == "__main__":
    right = 0
    for receipt, (vendor, amount, *_) in RECEIPTS:
        text = ask(receipt)
        got = parse_amount(text)
        right += got == amount
        mark = "ok   " if got == amount else "WRONG"
        near = re.search(r".{0,24}\d[.,]\d\d.{0,12}", text)[0].strip()
        print(f"{mark} {got!s:5} really {amount:7}   ...{near}")
    print(f"\n{right} of {len(RECEIPTS)} right")
