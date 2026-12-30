"""Model A gets 24 of 30 right and model B 26. Is B better?"""

import numpy as np

dice = np.random.default_rng(8)


def interval(right, cases, draws=20_000):
    """Draw new eval sets from the results we have, and see how the score moves."""
    results = np.arange(cases) < right
    scores = dice.choice(results, (draws, cases)).mean(axis=1)
    return np.quantile(scores, [0.025, 0.975])


def wrong_winner(cases, better=0.85, worse=0.80, draws=20_000):
    """How often does the weaker model look at least as good?"""
    b, w = dice.binomial(cases, better, draws), dice.binomial(cases, worse, draws)
    return (w >= b).mean()


if __name__ == "__main__":
    print("score        could be anything in")
    for right, cases in ((24, 30), (26, 30), (240, 300), (260, 300)):
        low, high = interval(right, cases)
        print(f"{right:3} of {cases:3}   {low:.0%} to {high:.0%}")
    print("\nB is right 85% of the time, A 80%. How often does A look as good?")
    for cases in (30, 100, 300, 1000):
        print(f"{cases:5} cases   {wrong_winner(cases):.0%}")
