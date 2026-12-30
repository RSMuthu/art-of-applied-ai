"""A model gives a probability. What you do with it depends on what mistakes cost."""

from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from invoices import make

CALL = 6  # dollars: someone phones the client before the due date
MISS = 25  # dollars: an invoice goes late and nobody called

X, _, late = make(6000)
train, choose, test = slice(0, 2000), slice(2000, 4000), slice(4000, 6000)
model = make_pipeline(StandardScaler(), LogisticRegression()).fit(X[train], late[train])


def score(rows, threshold):
    call = model.predict_proba(X[rows])[:, 1] >= threshold
    truth = late[rows] == 1
    hits, wasted = (call & truth).sum(), (call & ~truth).sum()
    missed = (~call & truth).sum()
    return {
        "right": (call == truth).mean(),
        "precision": hits / (hits + wasted),  # of the calls, how many were needed
        "recall": hits / (hits + missed),  # of the late ones, how many got a call
        "cost": CALL * (hits + wasted) + MISS * missed,
    }


if __name__ == "__main__":
    print("call if  right  precision  recall  cost of 2,000 invoices")
    options = [n / 100 for n in range(10, 95, 5)]
    for t in (0.1, 0.25, 0.5, 0.75, 0.9):
        s = score(choose, t)
        print(f"p>={t:.2f}  {s['right']:4.0%}  {s['precision']:9.0%}  "
              f"{s['recall']:6.0%}  ${s['cost']:,}")

    best = min(options, key=lambda t: score(choose, t)["cost"])
    print(f"\ncheapest on these rows: p>={best:.2f}")
    print(f"worked out by hand:     p>={CALL / MISS:.2f}  "
          f"(call when p x ${MISS} is more than ${CALL})")
    for t in (0.5, best):
        print(f"on 2,000 fresh invoices, p>={t:.2f} costs ${score(test, t)['cost']:,}")
    auc = roc_auc_score(late[test], model.predict_proba(X[test])[:, 1])
    print(f"ROC AUC: {auc:.2f}  (a late invoice outranks an on-time one this often)")
