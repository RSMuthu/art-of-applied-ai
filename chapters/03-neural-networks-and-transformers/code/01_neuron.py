"""One neuron is a weighted vote. It can't say "these two don't match". Three can."""

from itertools import product

import numpy as np

# Is the card from abroad? Is the billing address abroad? Check it if they differ.
X = np.array([[0, 0], [0, 1], [1, 0], [1, 1]])
check = np.array([0, 1, 1, 0])


def neuron(x, weights, bias):
    return np.maximum(0, x @ weights + bias)  # add up the votes, and drop negatives


settings = list(product(np.arange(-2, 2.1, 0.25), repeat=3))
scores = [np.mean((neuron(X, np.array(w), b) > 0) == check) for *w, b in settings]
print(f"one neuron, {len(settings):,} settings tried, best: {max(scores):.0%} right\n")

card_only = neuron(X, np.array([1, -1]), 0)  # fires if only the card is from abroad
bill_only = neuron(X, np.array([-1, 1]), 0)  # fires if only the address is
both = np.column_stack([card_only, bill_only])
answer = neuron(both, np.array([1, 1]), 0)

print("card  address  |  card only  address only  |  check it?")
for (card, address), (a, b), out in zip(X, both, answer):
    print(f"{card:4}  {address:7}  |  {a:9}  {b:12}  |  {out:9}")
print(f"three neurons in two layers: {np.mean(answer == check):.0%} right\n")

flat = X @ np.array([[1, -1], [-1, 1]]) @ np.array([1, 1])
print("same weights, without dropping the negatives:", flat)
