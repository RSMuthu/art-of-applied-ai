"""Made-up Tallybook invoices with a known pattern, to check what a model learns."""

import numpy as np

FEATURES = ["amount", "terms_days", "past_late_share", "past_invoices"]


def make(n, seed=0, typical_amount=490, typical_history=4):
    """Returns X (a row per invoice), days late (negative: early) and late (0 or 1)."""
    rng = np.random.default_rng(seed)
    amount = rng.lognormal(np.log(typical_amount), 0.8, size=n).round(2)
    terms = rng.choice([14, 30, 60], size=n, p=[0.3, 0.5, 0.2])
    history = rng.poisson(typical_history, size=n)
    share = np.where(history > 0, rng.beta(1.2, 3.5, size=n), 0.0).round(2)
    new_and_big = (history <= 2) & (amount > 800)  # a jump no straight line can follow
    days = (-8 + 22 * share + 1.2 * np.log(amount / 490) - 0.05 * (terms - 30)
            + 14 * new_and_big + rng.normal(0, 5, size=n))
    late = (days > 0).astype(int)
    return np.column_stack([amount, terms, share, history]), days, late


def split(*arrays, train=0.75):
    """First part to learn from, the rest to be judged on. Rows are already random."""
    cut = int(len(arrays[0]) * train)
    return [part for a in arrays for part in (a[:cut], a[cut:])]
