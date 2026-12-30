"""Ten facts go through five agents, from message to message. How many arrive?"""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from crew import ask  # noqa: E402

FACTS = {  # what it is, and the value
    "sales in 2025": "3,102,000", "profit before tax": "214,000",
    "share of the customer Velocargo": "46", "open bank loan": "640,000",
    "days to pay the loan back after a sale": "60",
    "claim of the injured customer": "310,000", "what the insurance pays": "200,000",
    "employees": "19", "trailers with bad steel": "900", "cost of a recall": "75,000"}
JOBS = ("the numbers", "the legal side", "the staff", "the products", "the summary")


def left(text):
    return sum(bool(re.search(rf"(?<![\d,]){value}(?![\d,]*\d)", text))
               for value in FACTS.values())


def chain(rule):
    """Each agent gets only the last message. How many facts are left after each?"""
    message = "\n".join(f"- {name}: {value}" for name, value in FACTS.items())
    counts = [left(message)]
    for job in JOBS:
        message = ask("chain", f"A colleague sends you this:\n{message}\n\nYou look "
                               f"after {job}. Write a message to the next colleague in "
                               "at most 90 words, and add a sentence of your own. "
                               + rule)
        counts.append(left(message))
    return counts, message.strip()


if __name__ == "__main__":
    print("facts that are still there after each agent")
    for name, rule in (("pass on what matters", "Pass on what they need to know."),
                       ("pass on every number", "Pass on every number that you got.")):
        counts, last = chain(rule)
        print(f"  {name:22}" + "".join(f"{n:4}" for n in counts))
        if name == "pass on what matters":
            message = last
    print(f"\nthe last message of the first row:\n{message}")
