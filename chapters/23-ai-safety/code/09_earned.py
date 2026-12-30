"""An agent earns its freedom. How many good runs are enough?"""

from math import comb

ACTIONS = {  # can we take it back, how often approved, and how often corrected
    "draft an answer": (True, 40, 9), "sort a ticket": (True, 120, 2),
    "send an answer": (False, 60, 0), "refund up to 50 euros": (False, 320, 1),
    "delete an account": (False, 500, 0)}
NEVER_ALONE = {"delete an account"}


def at_most(errors, runs, rate):
    """How likely are so few errors, if the true error rate were `rate`?"""
    return sum(comb(runs, k) * rate**k * (1 - rate)**(runs - k)
               for k in range(errors + 1))


def worst_case(errors, runs):
    """The highest error rate that still fits what we saw (95% sure)."""
    low, high = 0.0, 1.0
    for _ in range(40):
        middle = (low + high) / 2
        low, high = (middle, high) if at_most(errors, runs, middle) > 0.05 else (
            low, middle)
    return high


def level(action):
    undo, runs, errors = ACTIONS[action]
    worst = worst_case(errors, runs)
    if action in NEVER_ALONE:
        return worst, "a person decides, always"
    if worst > (0.10 if undo else 0.02):
        return worst, "a person decides"
    return worst, "alone, and we check samples"


if __name__ == "__main__":
    print("no error in   the true rate may still be")
    for runs in (5, 20, 60, 300):
        print(f"{runs:6} runs {worst_case(0, runs):18.1%}")
    print(f"\n{'':24} runs  errors  worst case")
    for action, (_, runs, errors) in ACTIONS.items():
        worst, verdict = level(action)
        print(f"{action:24} {runs:4} {errors:7} {worst:11.1%}   {verdict}")
