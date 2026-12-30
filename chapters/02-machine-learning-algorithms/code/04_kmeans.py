"""k-means from scratch: group support tickets without telling it any categories."""

import json
import os
from collections import Counter
from pathlib import Path

import litellm
import numpy as np

EMBED = os.getenv("COURSE_EMBED", "ollama/nomic-embed-text")
DATA = Path(__file__).parents[2] / "05-prompt-engineering/data/tickets.jsonl"


def kmeans(x, k, seed):
    """Returns each row's group, and how far rows sit from their group's center."""
    rng = np.random.default_rng(seed)
    centers = x[rng.choice(len(x), k, replace=False)]  # start on k random rows
    while True:
        distance = ((x[:, None] - centers) ** 2).sum(axis=2)
        group = distance.argmin(axis=1)  # 1. each row joins its nearest center
        moved = np.array([x[group == g].mean(axis=0) if (group == g).any()
                          else centers[g] for g in range(k)])
        if np.allclose(moved, centers):
            return group, distance.min(axis=1).sum()
        centers = moved  # 2. each center moves to the middle of its rows


def best_of(x, k, tries=20):
    """A bad random start gives bad groups, so keep the tightest of several."""
    return min((kmeans(x, k, seed) for seed in range(tries)), key=lambda r: r[1])


if __name__ == "__main__":
    tickets = [json.loads(line) for line in DATA.read_text().splitlines()]
    reply = litellm.embedding(EMBED, [t["text"] for t in tickets])
    x = np.array([row["embedding"] for row in reply.data])
    x /= np.linalg.norm(x, axis=1, keepdims=True)
    print(f"{len(tickets)} tickets, {x.shape[1]} numbers each\n")

    for k in range(2, 9):
        print(f"k={k}  spread {best_of(x, k)[1]:.2f}")

    group, _ = best_of(x, 5)
    for g in range(5):
        rows = [t for t, own in zip(tickets, group) if own == g]
        labels = Counter(t["category"] for t in rows).most_common()
        print(f"\ngroup {g}: " + ", ".join(f"{n} {name}" for name, n in labels))
        for t in rows[:2]:
            print(f"  {t['text'][:76]}")
