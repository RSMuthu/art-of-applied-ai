"""The same models from scikit-learn, each judged on five different splits."""

import time

from sklearn.dummy import DummyClassifier
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import cross_val_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier

from invoices import make

X, _, late = make(2000)

MODELS = {
    "always 'on time'": DummyClassifier(),
    "logistic regression": make_pipeline(StandardScaler(), LogisticRegression()),
    "one tree, no limit": DecisionTreeClassifier(random_state=0),
    "boosted trees": HistGradientBoostingClassifier(
        learning_rate=0.05, max_iter=100, max_depth=3),
}

print(f"{'':20} right  worst to best split  train    1 answer")
results = {}
for name, model in MODELS.items():
    # Five rounds: each trains on four fifths and is judged on the fifth left out.
    results[name] = scores = cross_val_score(model, X, late, cv=5)
    start = time.perf_counter()
    model.fit(X, late)
    trained = time.perf_counter()
    for _ in range(100):
        model.predict_proba(X[:1])
    answered = (time.perf_counter() - trained) / 100
    print(f"{name:20} {scores.mean():5.1%}  {scores.min():.1%} to {scores.max():.1%}"
          f"       {(trained - start) * 1000:4.0f} ms  {answered * 1000:.2f} ms")

gap = results["boosted trees"] - results["logistic regression"]
print(f"\nboosted minus logistic, split by split: "
      + "  ".join(f"{g * 100:+.1f}" for g in gap))
