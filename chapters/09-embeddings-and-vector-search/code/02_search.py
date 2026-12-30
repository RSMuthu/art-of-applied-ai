"""Exact search: one matrix multiplication and a sort. How far does it go?"""

import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from embed import embed  # noqa: E402

DIMENSIONS = 768


def search(vectors, query, k=5):
    scores = vectors @ query
    best = np.argpartition(-scores, k)[:k]  # the k best, in any order
    return best[np.argsort(-scores[best])]


def random_units(n, dice):
    vectors = dice.standard_normal((n, DIMENSIONS), dtype=np.float32)
    return vectors / np.linalg.norm(vectors, axis=1, keepdims=True)


if __name__ == "__main__":
    dice = np.random.default_rng(9)
    print("  vectors   memory, MB   ms per search")
    for n in (1_000, 10_000, 100_000, 1_000_000):
        vectors = random_units(n, dice)
        queries = random_units(20, dice)
        search(vectors, queries[0])  # warm up
        start = time.perf_counter()
        for query in queries:
            search(vectors, query)
        ms = (time.perf_counter() - start) / len(queries) * 1000
        print(f"{n:9,} {vectors.nbytes / 1e6:12,.0f} {ms:15.2f}")
    embed(["warm up"], kind="search_query")
    start = time.perf_counter()
    for n in range(20):
        embed([f"How do I pay invoice {n}?"], kind="search_query")
    ms = (time.perf_counter() - start) / 20 * 1000
    print(f"\nembedding one question: {ms:.0f} ms")
