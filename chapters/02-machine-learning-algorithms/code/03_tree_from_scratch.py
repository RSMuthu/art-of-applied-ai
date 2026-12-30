"""A decision tree is nested ifs, chosen by the data. Boosting adds up many trees."""

import numpy as np

from invoices import FEATURES, make, split

X, _, late = make(2000)
x, x_new, y, y_new = split(X, late)


def grow(x, target, depth):
    """Split where the two sides differ most, then do the same on each side."""
    if depth == 0:
        return target.mean()
    best = (0, None, None)
    for f in range(x.shape[1]):
        for cut in np.unique(np.quantile(x[:, f], np.linspace(0.05, 0.95, 19))):
            left = x[:, f] <= cut
            n = left.sum()
            if 0 < n < len(target):
                gap = target[left].mean() - target[~left].mean()
                gain = gap**2 * n * (len(target) - n)  # squared error removed
                best = max(best, (gain, f, cut), key=lambda b: b[0])
    if best[1] is None:
        return target.mean()
    _, f, cut = best
    left = x[:, f] <= cut
    return (f, cut, grow(x[left], target[left], depth - 1),
            grow(x[~left], target[~left], depth - 1))


def ask(tree, row):
    while isinstance(tree, tuple):
        f, cut, below, above = tree
        tree = below if row[f] <= cut else above
    return tree


def show(tree, indent="", answer=""):
    if not isinstance(tree, tuple):
        return print(f"{indent}{answer}{tree:.0%} late")
    print(f"{indent}{answer}{FEATURES[tree[0]]} <= {tree[1]:.2f}?")
    show(tree[2], indent + "  ", "yes: ")
    show(tree[3], indent + "  ", "no:  ")


def right(scores, truth):
    return f"{((np.array(scores) > 0.5) == truth).mean():.0%}"


show(grow(x, y, depth=2))
print("\ntwo levels deeper, for clients who are rarely late:")
show(grow(x, y, depth=4)[2][2])
print("\none tree     seen   new")
for depth in (2, 4, 12):
    tree = grow(x, y, depth)
    print(f"depth {depth:2}     {right([ask(tree, r) for r in x], y):>4}  "
          f"{right([ask(tree, r) for r in x_new], y_new):>4}")

print("\nboosting     seen   new")
p, p_new = np.full(len(y), y.mean()), np.full(len(y_new), y.mean())
for n in range(1, 61):
    tree = grow(x, y - p, depth=2)  # the next tree learns what is still wrong
    p += 0.2 * np.array([ask(tree, r) for r in x])
    p_new += 0.2 * np.array([ask(tree, r) for r in x_new])
    if n in (1, 10, 60):
        print(f"{n:2} trees     {right(p, y):>4}  {right(p_new, y_new):>4}")
