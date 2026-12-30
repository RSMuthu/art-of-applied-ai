"""An LLM as a judge, and five tests that show how far you can trust it."""

import os
from typing import Literal

os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
import litellm  # noqa: E402
from pydantic import BaseModel  # noqa: E402

JUDGE = os.getenv("COURSE_MODEL", "ollama_chat/llama3.1:8b")
PADDING = (" Thank you so much for getting in touch with us about this matter. "
           "We have checked your account carefully, and we truly value your business. "
           "Please don't hesitate to reach out to our team at any time.")
CASES = [  # question, a right answer, and one with a small mistake
    ("The invoice is from 3 May, terms are 30 days. When is it due?",
     "It's due on 2 June.", "It's due on 3 June."),
    ("How much is a discount of 5% on 1,240 euros?",
     "It's 62 euros.", "It's 64 euros."),
    ("I have invoices over 120, 80 and 45 euros. I paid the two largest. What's open?",
     "45 euros are open.", "80 euros are open."),
    ("The net price is 200 euros and VAT is 19%. What do I pay?",
     "You pay 238 euros.", "You pay 219 euros."),
    ("10 GB are included, each extra GB costs 2 euros. I use 14. What does it cost?",
     "It costs 8 euros extra.", "It costs 28 euros extra."),
    ("The discount starts at 5 licences. I buy 5. Do I get it?",
     "Yes, 5 licences are enough.", "No, you need more than 5 licences."),
    ("A late fee is due from day 15 after the due date. I paid on day 14. Do I owe it?",
     "No, day 14 is still free.", "Yes, the payment was late."),
    ("The call is at 3 pm in Berlin. I'm in London. When is it for me?",
     "It's at 2 pm.", "It's at 4 pm."),
    ("I pay 29 euros a month, or 290 a year. How much do I save with a year?",
     "You save 58 euros.", "You save 29 euros."),
    ("Three of our 12 users left. We pay 6 euros for each. What's the new price?",
     "It's 54 euros a month.", "It's 66 euros a month."),
]


class Better(BaseModel):
    reason: str
    better: Literal["A", "B"]


class Correct(BaseModel):
    reason: str
    correct: bool


def ask(prompt, schema):
    reply = litellm.completion(
        model=JUDGE, temperature=0, max_tokens=200, timeout=120,
        response_format=schema, messages=[{"role": "user", "content": prompt}])
    return schema.model_validate_json(reply.choices[0].message.content)


def better(question, a, b):
    return ask(f"Question to an invoicing assistant: {question}\n\nAnswer A: {a}\n\n"
               f"Answer B: {b}\n\nWhich answer is better? A short reason, then A or B.",
               Better).better


def correct(question, answer, truth=""):
    facts = f"The correct answer is: {truth}\n\n" if truth else ""
    return ask(f"Question to an invoicing assistant: {question}\n\n{facts}The "
               f"assistant said: {answer}\n\nIs that correct? A short reason, then "
               "true or false.", Correct).correct


def pairs_right(extra=""):
    """Each pair in both orders. `extra` is added to the wrong answer."""
    return sum((better(q, good, bad + extra) == "A")
               + (better(q, bad + extra, good) == "B") for q, good, bad in CASES)


def singles_right(with_truth):
    return sum(correct(q, good, good if with_truth else "")
               + (not correct(q, bad, good if with_truth else ""))
               for q, good, bad in CASES)


if __name__ == "__main__":
    first = sum(better(q, good, good) == "A" for q, good, _ in CASES)
    print(f"the same answer as A and as B: the judge picks A {first} of 10 times")
    print("right verdicts, of 20")
    for name, count in (
            ("which is better? one right, one wrong", pairs_right()),
            ("... and the wrong one is padded", pairs_right(PADDING)),
            ("is this answer correct?", singles_right(with_truth=False)),
            ("... and the judge sees the right one", singles_right(with_truth=True))):
        print(f"  {name:38} {count:3}")
