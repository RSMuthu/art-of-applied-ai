"""Every agent may hire helpers. And the helpers? This one runs without a model."""

import random


class TooExpensive(Exception):
    pass


class Budget:
    """One meter for the whole team. It's shared, so nobody can hide a helper."""

    def __init__(self, tokens, agents):
        self.tokens, self.agents, self.spent, self.hired = tokens, agents, 0, 0

    def hire(self):
        if self.hired == self.agents:
            raise TooExpensive(f"{self.agents} agents are enough")
        self.hired += 1

    def pay(self, tokens):
        self.spent += tokens
        if self.spent > self.tokens:
            raise TooExpensive(f"more than {self.tokens:,} tokens")


def work(budget, dice, depth=0, deepest=6):
    """In 45 of 100 cases the task looks too large, and the agent hires three others."""
    budget.hire()
    budget.pay(dice.randrange(3_000, 9_000))
    if depth < deepest and (depth == 0 or dice.random() < 0.45):
        for _ in range(3):
            work(budget, dice, depth + 1)


def run(seed, tokens=10**9, agents=10**9):
    budget = Budget(tokens, agents)
    try:
        work(budget, random.Random(seed))
        return budget, "done"
    except TooExpensive as reason:
        return budget, f"stopped: {reason}"


if __name__ == "__main__":
    print("the same task, on five days")
    for day in range(1, 6):
        free, _ = run(day)
        capped, end = run(day, tokens=150_000, agents=12)
        print(f"  day {day}: {free.hired:3} agents, {free.spent:7,} tokens    with a "
              f"cap: {capped.hired:2} agents, {capped.spent:6,}, {end.split(':')[0]}")
