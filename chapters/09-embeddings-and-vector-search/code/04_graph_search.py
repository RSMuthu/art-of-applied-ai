"""Approximate search on a graph: walk from neighbour to neighbour towards the query."""

import heapq

import numpy as np

dice = np.random.default_rng(4)


def points(n, dimensions=64, hidden=12):
    """Vectors like embeddings: many numbers, but only a few independent directions."""
    if not hasattr(points, "mix"):
        points.mix = dice.standard_normal((hidden, dimensions))
    vectors = dice.standard_normal((n, hidden)) @ points.mix
    return (vectors / np.linalg.norm(vectors, axis=1, keepdims=True)).astype(np.float32)


def walk(vectors, links, query, ef, start=0):
    """Keep the ef best points seen so far. Stop when no open point is better."""
    seen = {start}
    score = float(vectors[start] @ query)
    open_points, best = [(-score, start)], [(score, start)]
    while open_points:
        score, here = heapq.heappop(open_points)
        if -score < best[0][0] and len(best) == ef:
            break
        new = [p for p in links[here] if p not in seen]
        seen.update(new)
        for score, p in zip((vectors[new] @ query).tolist(), new):
            if len(best) < ef or score > best[0][0]:
                heapq.heappush(open_points, (-score, p))
                heapq.heappush(best, (score, p))
                if len(best) > ef:
                    heapq.heappop(best)
    return [p for _, p in sorted(best, reverse=True)], len(seen)


def build(vectors, m=12, ef=40):
    """Add one point after the other, and link it to the m closest that we find."""
    links = [[]]
    for i in range(1, len(vectors)):
        near, _ = walk(vectors, links, vectors[i], ef)
        links.append(near[:m])
        for p in near[:m]:
            links[p].append(i)
    return links


if __name__ == "__main__":
    vectors, queries = points(20_000), points(200)
    links = build(vectors)
    truth = [set(np.argsort(-(vectors @ q))[:10]) for q in queries]
    print(f"{len(vectors):,} points, {np.mean([len(x) for x in links]):.0f} links each")
    print("ef      recall@10   points compared")
    for ef in (10, 20, 50, 100, 200):
        found = [walk(vectors, links, q, ef) for q in queries]
        recall = np.mean([len(t & set(f[:10])) / 10 for t, (f, _) in zip(truth, found)])
        compared = np.mean([n for _, n in found])
        print(f"{ef:3} {recall:13.0%} {compared:17,.0f}")
    print(f"all {'100%':>13} {len(vectors):17,}")
