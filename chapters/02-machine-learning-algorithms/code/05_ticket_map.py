"""PCA from scratch: 768 numbers per ticket, squeezed down to a few."""

import json
import os
from pathlib import Path

import litellm
import numpy as np

EMBED = os.getenv("COURSE_EMBED", "ollama/nomic-embed-text")
DATA = Path(__file__).parents[2] / "05-prompt-engineering/data/tickets.jsonl"


def squeeze(x, k):
    """Keep the k directions in which the rows differ most."""
    x = x - x.mean(axis=0)
    _, size, directions = np.linalg.svd(x, full_matrices=False)
    return x @ directions[:k].T, (size[:k] ** 2).sum() / (size**2).sum()


def neighbor_agrees(x, labels):
    """How often a row's nearest neighbor has the same label."""
    distance = ((x[:, None] - x) ** 2).sum(axis=2)
    np.fill_diagonal(distance, np.inf)  # a row is not its own neighbor
    return (labels[distance.argmin(axis=1)] == labels).mean()


if __name__ == "__main__":
    tickets = [json.loads(line) for line in DATA.read_text().splitlines()]
    reply = litellm.embedding(EMBED, [t["text"] for t in tickets])
    x = np.array([row["embedding"] for row in reply.data])
    x /= np.linalg.norm(x, axis=1, keepdims=True)
    labels = np.array([t["category"] for t in tickets])

    print("numbers kept  spread kept  nearest ticket has the same category")
    for k in (2, 5, 10, 20):
        small, kept = squeeze(x, k)
        print(f"{k:12}  {kept:11.0%}  {neighbor_agrees(small, labels):.0%}")
    print(f"{x.shape[1]:12}  {1:11.0%}  {neighbor_agrees(x, labels):.0%}")
