"""Ten copies of one page fill the results. Skip what's nearly the same."""

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from embed import embed  # noqa: E402

TEXTS = [f"Refunds are paid within 14 days. Page saved on {day} March 2026."
         for day in range(1, 11)] + [
    "Refunds over 500 euros need the approval of a manager.",
    "A refund goes to the card or account that the money came from.",
    "Shipping costs are only refunded when the product was faulty.",
    "Exports run every night at two."]


def top(vectors, query, k=4, limit=1.0):
    """The k best, but none that's closer than `limit` to one we already have."""
    chosen = []
    for i in np.argsort(-(vectors @ query)):
        if all(vectors[i] @ vectors[j] < limit for j in chosen):
            chosen.append(i)
        if len(chosen) == k:
            break
    return chosen


if __name__ == "__main__":
    vectors = embed(TEXTS)
    query = embed(["How do refunds work?"], kind="search_query")[0]
    print("two copies:", round(float(vectors[0] @ vectors[9]), 3),
          "  two different rules:", round(float(vectors[0] @ vectors[10]), 3))
    for name, limit in (("as they come", 1.1), ("without near copies", 0.95)):
        print(name)
        for i in top(vectors, query, limit=limit):
            print("  ", TEXTS[i])
