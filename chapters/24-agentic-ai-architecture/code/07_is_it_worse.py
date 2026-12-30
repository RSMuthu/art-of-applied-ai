""""The AI is worse than last month." Can we say yes or no?"""

import random
from math import comb

GOOD = 0.95  # of all answers last month, judged by people
TARGET = 0.93  # what we've promised, over four weeks


def chances(n, rate):
    """How likely are 0, 1, 2 ... n good answers, if the true share is `rate`?"""
    return [comb(n, k) * rate**k * (1 - rate)**(n - k) for k in range(n + 1)]


def limit(n):
    """The largest number of good answers that would be a surprise (1 of 100 weeks)."""
    total = 0
    for k, chance in enumerate(chances(n, GOOD)):
        total += chance
        if total >= 0.01:
            return k - 1


if __name__ == "__main__":
    print("judged a week   alarm below   we notice a drop to 92%   to 85%")
    for n in (50, 200, 500, 1000):
        k = limit(n)
        print(f"{n:13} {(k + 1) / n:12.1%} {sum(chances(n, 0.92)[:k + 1]):18.0%} "
              f"{sum(chances(n, 0.85)[:k + 1]):18.0%}")
    print(f"\nthe budget: {1 - TARGET:.0%} of 800 judged answers may be bad, that's "
          f"{round((1 - TARGET) * 800)}")
    dice, spent = random.Random(5), 0
    for week, true in enumerate((0.95, 0.95, 0.90, 0.90), 1):  # a new prompt in week 3
        bad = sum(dice.random() > true for _ in range(200))
        spent += bad
        rest = round((1 - TARGET) * 800) - spent
        print(f"  week {week}: {bad:2} bad, {max(rest, 0):2} left"
              + ("   -> no new releases, repair it first" if rest <= 0 else ""))
