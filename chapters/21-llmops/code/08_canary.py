"""Show the new version to a few customers first. How many, and for how long?"""

import hashlib
import random

TICKETS_A_DAY = 400
OLD, NEW = 0.25, 0.35  # the share of labels that a colleague has to correct


def gets_new(customer, percent, release="v2"):
    """The same customer always gets the same version, without a list anywhere."""
    number = int(hashlib.sha256(f"{release}/{customer}".encode()).hexdigest(), 16)
    return number % 100 < percent


def surely_worse(old, n_old, new, n_new):
    """Is the gap larger than luck makes it? Wrong 1 time in 40, for each look."""
    if not n_old or not n_new:
        return False
    both = (old + new) / (n_old + n_new)
    noise = (both * (1 - both) * (1 / n_old + 1 / n_new)) ** 0.5
    return noise > 0 and (new / n_new - old / n_old) / noise > 1.96


def days_until_we_know(percent, dice, most=60, bad=NEW):
    """Looks once a day. Returns the day, or None if there was never an alarm."""
    old = n_old = new = n_new = 0
    for day in range(1, most + 1):
        for _ in range(TICKETS_A_DAY):
            if dice.random() * 100 < percent:
                n_new, new = n_new + 1, new + (dice.random() < bad)
            else:
                n_old, old = n_old + 1, old + (dice.random() < OLD)
        if n_new >= 50 and surely_worse(old, n_old, new, n_new):
            return day, n_new * (bad - OLD)
    return None, n_new * (bad - OLD)


if __name__ == "__main__":
    customers = [f"customer-{n}" for n in range(1000)]
    print("who gets the new version, out of 1,000 customers")
    small, large = ({c for c in customers if gets_new(c, p)} for p in (10, 30))
    print(f"  at 10%: {len(small)}, at 30%: {len(large)}, "
          f"and {len(small & large)} of the first {len(small)} are still in")
    print(f"\na bad version: {NEW:.0%} to correct, before it was {OLD:.0%}")
    print("share   days until we know   tickets that it made worse")
    for percent in (1, 5, 10, 25, 50):
        dice = random.Random(21)
        runs = sorted((day or 60, harm) for day, harm in (
            days_until_we_know(percent, dice) for _ in range(200)))
        middle = runs[len(runs) // 2][0]
        slow = runs[int(len(runs) * 0.9)][0]
        harm = sum(h for _, h in runs) / len(runs)
        print(f"{percent:4}%   {middle:3} (unlucky: {slow:2}) {harm:22.0f}")
    dice = random.Random(21)
    print()
    for days in (2, 14):
        alarms = sum(days_until_we_know(10, dice, days, bad=OLD)[0] is not None
                     for _ in range(1000))
        print(f"the same version twice, {days:2} days: {alarms:3} alarms in 1,000")
