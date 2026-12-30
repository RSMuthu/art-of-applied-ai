"""99% offline, useless live: a column that is filled in after the answer is known."""

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.metrics import roc_auc_score

from invoices import FEATURES, make, split

X, _, late = make(4000)
rng = np.random.default_rng(1)
# The export was made today, months after these invoices were due. Reminders go out
# only once an invoice is late, and now and then by mistake.
by_mistake = rng.random(len(late)) < 0.02
reminders = np.where(late == 1, 1 + rng.poisson(2, len(late)), by_mistake)
export = np.column_stack([X, reminders])
names = FEATURES + ["reminders_sent"]

x, x_new, y, y_new = split(export, late)
model = HistGradientBoostingClassifier(random_state=0).fit(x, y)
print(f"offline, on held-out rows:     {model.score(x_new, y_new):.0%} right")

live = x_new.copy()
live[:, -1] = 0  # on the day an invoice goes out, nobody has been reminded yet
print(f"live, on the day it goes out:  {model.score(live, y_new):.0%} right")
print(f"invoices it calls late, live:  {model.predict(live).sum()} of {len(live)}\n")

print("each column alone (0.5 is a coin flip, 1.0 is suspicious)")
for i, name in enumerate(names):
    auc = roc_auc_score(y, x[:, i])
    auc = max(auc, 1 - auc)  # a column that falls as lateness rises tells as much
    print(f"  {name:16} {auc:.2f}{'  <- look here' if auc > 0.95 else ''}")

honest = HistGradientBoostingClassifier(random_state=0).fit(x[:, :-1], y)
print(f"\nwithout it, offline and live:  {honest.score(live[:, :-1], y_new):.0%} right")
