"""Same model, same invoices, different answers: the API builds features its own way."""

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from invoices import make, split


def training_features(row):  # lives in the notebook: the warehouse stores dollars
    return [row["amount"], row["terms_days"], row["late_share"], row["history"]]


def api_features(event):  # rewritten for the API: the payment event carries cents
    return [event["amount"], event["terms_days"], event["late_share"], event["history"]]


def features(amount_cents, terms_days, late_share, history):
    """The fix: one function for both, with the unit in the name."""
    return [amount_cents / 100, terms_days, late_share, history]


X, _, late = make(2000)
NAMES = ("amount", "terms_days", "late_share", "history")
rows = [dict(zip(NAMES, r)) for r in X.tolist()]
events = [r | {"amount": round(r["amount"] * 100)} for r in rows]
row_train, row_new, event_train, event_new, y, y_new = split(rows, events, late)

model = make_pipeline(StandardScaler(), LogisticRegression())
model.fit([training_features(r) for r in row_train], y)
offline = model.predict([training_features(r) for r in row_new])
live = model.predict([api_features(e) for e in event_new])
print(f"offline {(offline == y_new).mean():.0%} right, calls {offline.mean():.0%} late")
print(f"live    {(live == y_new).mean():.0%} right, calls {live.mean():.0%} late")
print(f"same invoice, different answer: {(offline != live).mean():.0%}")


def shared(event):
    return features(event["amount"], event["terms_days"], event["late_share"],
                    event["history"])


model.fit([shared(e) for e in event_train], y)
fixed = model.predict([shared(e) for e in event_new])
print(f"\none shared function: {(fixed == y_new).mean():.0%} right, "
      f"{(fixed != offline).sum()} answers differ from offline")
