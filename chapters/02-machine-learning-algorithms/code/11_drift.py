"""Nobody touched the model. The customers changed."""

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from invoices import make


def month(n):
    """From month 4 on, sales wins bigger clients, and more of them are new."""
    moved = max(0, n - 3)
    return make(2000, seed=n, typical_amount=490 * 1.15**moved,
                typical_history=4 - 0.5 * moved)


def psi(before, now, bins=10):
    """Population stability index: how far a column has moved. 0 means not at all."""
    edges = np.quantile(before, np.linspace(0, 1, bins + 1)[1:-1])
    share = [np.bincount(np.searchsorted(edges, v), minlength=bins) / len(v)
             for v in (before, now)]
    a, b = np.clip(share, 0.001, None)  # an empty bin would divide by zero
    return ((b - a) * np.log(b / a)).sum()


def train(months):
    X, _, late = (np.concatenate(part) for part in zip(*map(month, months)))
    return make_pipeline(StandardScaler(), LogisticRegression()).fit(X, late), X


model, X_then = train([1, 2, 3])
print("                               how far the column moved (PSI)")
print("month  late  right  retrained  amount  past_invoices")
for n in range(4, 10):
    X, _, late = month(n)
    fresh, _ = train([n - 3, n - 2, n - 1])  # what a monthly retrain would have used
    amount, history = (psi(X_then[:, i], X[:, i]) for i in (0, 3))
    print(f"{n:5}  {late.mean():4.0%}  {model.score(X, late):5.0%}  "
          f"{fresh.score(X, late):9.0%}  {amount:6.2f}  {history:13.2f}"
          f"{'  alert' if max(amount, history) > 0.25 else ''}")
