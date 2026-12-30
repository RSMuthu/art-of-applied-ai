"""The model that is 97% right and never finds what you built it for."""

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from invoices import make, split

X, days, _ = make(20000)
very_late = (days > 14).astype(int)  # two weeks over: these often end as a write-off
x, x_new, y, y_new = split(X, very_late)
print(f"very late: {y_new.sum()} of {len(y_new):,} new invoices ({y_new.mean():.1%})\n")


def report(name, flagged):
    (_, false_alarm), (missed, found) = confusion_matrix(y_new, flagged)
    right = (flagged == y_new).mean()
    print(f"{name:22} {right:5.1%}  {found:5} {missed:7} {false_alarm:13}")


print(f"{'':22} right  found  missed  false alarms")
report("never flag anything", np.zeros(len(y_new), int))
plain = make_pipeline(StandardScaler(), LogisticRegression()).fit(x, y)
report("plain model, p>=0.50", plain.predict(x_new))
p = plain.predict_proba(x_new)[:, 1]
report("plain model, p>=0.10", (p >= 0.10).astype(int))
weighted = make_pipeline(
    StandardScaler(), LogisticRegression(class_weight="balanced")).fit(x, y)
report("weighted, p>=0.50", weighted.predict(x_new))
q = weighted.predict_proba(x_new)[:, 1]
print(f"\naverage p: plain {p.mean():.1%}, weighted {q.mean():.1%}, "
      f"really very late {y_new.mean():.1%}")
