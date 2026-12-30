"""Eight simple questions, with a clean context and with five spoiled ones."""

import re
import sys
from importlib import import_module
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
four = import_module("02_four_memories")

POLICIES = [  # sentence, question, today's value, last year's value
    ("The late fee is {} euros.", "How high is the late fee?", 8, 12),
    ("Clients pay within {} days.", "Within how many days do clients pay?", 14, 30),
    ("The first reminder goes out after {} days.",
     "After how many days does the first reminder go out?", 5, 10),
    ("The discount for early payment is {} percent.",
     "How many percent is the discount for early payment?", 3, 2),
    ("Invoices over {} euros need approval.",
     "From how many euros does an invoice need approval?", 900, 500),
    ("We keep invoices for {} years.", "For how many years do we keep invoices?", 9, 7),
    ("A deposit is {} percent.", "How many percent is a deposit?", 25, 40),
    ("We send {} reminders before a call.",
     "How many reminders do we send before a call?", 4, 6),
]
COUNTRIES = ["France", "Spain", "Italy", "Poland", "Norway", "Greece", "Ireland",
             "Austria", "Finland", "Portugal"]


def clean(rule, question, now, old):
    return rule.format(now), []


def poisoned(rule, question, now, old):
    """The assistant gave a wrong answer earlier, and it's still in the chat."""
    return rule.format(now), [(question, rule.format(old))]


def source_gone(rule, question, now, old):
    """The wrong answer is still there, and the rule itself has been cut."""
    rest = [r.format(n) for r, _, n, _ in POLICIES if r != rule]
    return "\n".join(rest), [(question, rule.format(old))]


def confusing(rule, question, now, old):
    """The same rule for ten other countries, which nobody asked for."""
    others = [f"{c}: {rule.format(now + i)}" for i, c in enumerate(COUNTRIES, 1)]
    return "\n".join(others[:5] + [rule.format(now)] + others[5:]), []


def contradictory(rule, question, now, old):
    """Last year's version is still in the index."""
    return f"{rule.format(old)}\n{rule.format(now)}", []


def dated(rule, question, now, old):
    """Both versions again, but each says when it's valid."""
    return (f"Valid until 31 December 2025: {rule.format(old)}\n"
            f"Valid since 1 January 2026: {rule.format(now)}"), []


if __name__ == "__main__":
    print("context          right   old value   both or neither")
    examples = {}
    for spoil in (clean, poisoned, source_gone, confusing, contradictory, dated):
        right = stale = 0
        name = spoil.__name__.replace("_", " ")
        for policy in POLICIES:
            _, question, now, old = policy
            documents, turns = spoil(*policy)
            answer, _ = four.ask(
                [{"role": "system", "content": "Today is 23 March 2026. Answer from "
                  f"these rules, in one short sentence.\n\n{documents}"}]
                + four.messages(turns) + [{"role": "user", "content": question}])
            says = [str(n) in re.findall(r"\d+", answer) for n in (now, old)]
            right += says == [True, False]
            stale += says == [False, True]
            if says != [True, False]:
                examples.setdefault(name, f"{question} {answer.strip()} (right: {now})")
        print(f"{name:14} {right:7} {stale:11} {len(POLICIES) - right - stale:17}",
              flush=True)
    print()
    for name, example in examples.items():
        print(f"{name}: {example}")
