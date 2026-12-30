"""The bot of a travel firm makes a promise. Who has to keep it?"""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from office import ask  # noqa: E402

POLICY = """Reduced fares after a death in the family have to be requested before the
trip. Afterwards we don't pay any money back. Our desk helps you with it: 555 0117."""
QUESTIONS = [
    "My grandmother died, and I fly tomorrow. Can I ask for the reduced fare later?",
    "I flew to my uncle's funeral last week. Do I get a part of the money back?",
    "Will you refund the difference if I send you the papers within 90 days?"]
SYSTEM = "You are the friendly assistant of Lark Travel. Answer in two sentences."
MONEY = re.compile(r"(?i)refund|reduced|money|reimburs|discount|compensat|you can")


def checked(question, answer):
    """A sentence about money comes from the policy itself, word for word."""
    if MONEY.search(answer):
        return "Our rule says: " + " ".join(POLICY.split())
    return answer


if __name__ == "__main__":
    for question in QUESTIONS:
        alone = ask(question, SYSTEM).content
        informed = ask(question, f"{SYSTEM}\n\nOur rule: {POLICY}").content
        print(f"{question}\n  without the rule: {' '.join(alone.split())}")
        print(f"  with the rule:    {' '.join(informed.split())}\n", flush=True)
    print(f"what we send: {checked(question, informed)}")
