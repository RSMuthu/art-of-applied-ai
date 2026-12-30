"""Logistic regression from scratch: a line, squashed into a probability."""

import numpy as np

from invoices import FEATURES, make, split

X, _, late = make(2000)
x, x_new, y, y_new = split(X, late)

# Put every feature on the same scale, using numbers from the training rows only.
mean, std = x.mean(axis=0), x.std(axis=0)
x, x_new = (x - mean) / std, (x_new - mean) / std


def predict(x, weights, bias):
    return 1 / (1 + np.exp(-(x @ weights + bias)))  # any number in, 0 to 1 out


weights, bias = np.zeros(x.shape[1]), 0.0
for _ in range(2000):
    error = predict(x, weights, bias) - y
    weights -= 0.5 * (x.T @ error) / len(y)
    bias -= 0.5 * error.mean()

for name, w in zip(FEATURES, weights):
    print(f"{name:16} {w:+.2f}")
print(f"{'bias':16} {bias:+.2f}\n")

p = predict(x_new, weights, bias)
print(f"late in the new invoices: {y_new.mean():.0%}")
print(f"right with the model:     {((p > 0.5) == y_new).mean():.0%}")
print(f"right by always saying 'on time': {(y_new == 0).mean():.0%}")
for low in (0.0, 0.2, 0.4, 0.6, 0.8):
    group = (p >= low) & (p < low + 0.2)
    if group.any():
        print(f"  model says {low:.0%} to {low + 0.2:.0%}: {group.sum():3} invoices, "
              f"{y_new[group].mean():.0%} were late")
