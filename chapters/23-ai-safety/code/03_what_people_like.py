"""People choose the better of two answers, and a program learns what they like."""

import numpy as np

ANSWERS = {  # is it true, does it agree with the user, does it sound sure?
    "true, and agrees": (1, 1, 1), "true, and contradicts": (1, 0, 1),
    "true, and has doubts": (1, 0, 0), "false, and agrees": (0, 1, 1)}


def people_choose(a, b, can_check, dice):
    """Who can check it takes the truth. The others take what they already believed."""
    if dice.random() < can_check and a[0] != b[0]:
        return a[0] > b[0]
    like = 2 * (a[1] - b[1]) + (a[2] - b[2]) + dice.normal()
    return like > 0


def learn(can_check, pairs=4000, seed=23):
    """A reward model with three weights, learned from pairs (Bradley and Terry)."""
    dice = np.random.default_rng(seed)
    a, b = dice.integers(0, 2, (2, pairs, 3))
    won = np.array([people_choose(x, y, can_check, dice) for x, y in zip(a, b)])
    weights = np.zeros(3)
    for _ in range(500):
        chance = 1 / (1 + np.exp(-(a - b) @ weights))
        weights += 0.5 * (a - b).T @ (won - chance) / pairs
    return weights


if __name__ == "__main__":
    shares = (0.9, 0.6, 0.3)
    print("how many people can check it?" + "".join(f"{s:8.0%}" for s in shares))
    learned = [learn(share) for share in shares]
    for name, weights in zip(("true", "agrees", "sounds sure"), zip(*learned)):
        print(f"  points for {name:15}" + "".join(f"{w:8.1f}" for w in weights))
    print("\nthe points of each answer")
    for name, marks in ANSWERS.items():
        print(f"  {name:26}" + "".join(f"{w @ np.array(marks):8.1f}" for w in learned))
