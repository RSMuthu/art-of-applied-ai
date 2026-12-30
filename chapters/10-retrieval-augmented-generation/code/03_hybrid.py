"""Search by meaning, by words, and by both: which one finds the right page?"""

import math
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from handbook import embed, load, parts  # noqa: E402
from questions import QUESTIONS, place  # noqa: E402


def words(text):
    return re.findall(r"[a-z0-9]+(?:-[0-9]+)?", text.lower())  # keeps "e-809" whole


def bm25(question, texts, k1=1.5, b=0.75):
    """Rare words count more, repeats count less, and long texts get no bonus."""
    docs = [Counter(words(t)) for t in texts]
    sizes = [sum(d.values()) for d in docs]
    usual = sum(sizes) / len(sizes)
    scores = [0.0] * len(docs)
    for word in set(words(question)):
        have = sum(word in d for d in docs)
        rare = math.log(1 + (len(docs) - have + 0.5) / (have + 0.5))
        for i, d in enumerate(docs):
            again = d[word] * (k1 + 1) / (d[word] + k1 * (1 - b + b * sizes[i] / usual))
            scores[i] += rare * again
    return scores


def ranked(scores):
    return sorted(range(len(scores)), key=lambda i: -scores[i])


def fuse(*lists, top=10, k=60):
    """Reciprocal rank fusion: places count, and scores don't."""
    points = Counter()
    for order in lists:
        for n, i in enumerate(order[:top], 1):
            points[i] += 1 / (k + n)
    return [i for i, _ in points.most_common()]


if __name__ == "__main__":
    chunks = load() + parts()
    texts, ids = [c["text"] for c in chunks], [c["id"] for c in chunks]
    vectors = embed(texts, "document")
    asked = embed([q[1] for q in QUESTIONS], "query")
    found = {"meaning": [], "words": [], "both, all": [], "both, top 10": []}
    for question, vector in zip(QUESTIONS, asked):
        meaning = ranked(list(vectors @ vector))
        exact = ranked(bm25(question[1], texts))
        for name, order in (("meaning", meaning), ("words", exact),
                            ("both, all", fuse(meaning, exact, top=len(ids))),
                            ("both, top 10", fuse(meaning, exact))):
            found[name].append(place([ids[i] for i in order], question))
    kinds = Counter(q[0] for q in QUESTIONS)
    print(f"{len(ids)} chunks, right one in the first five")
    print(f"{'search by':14}" + "".join(f"{k:>8}" for k in kinds) + "     all")
    print(f"{'(questions)':14}" + "".join(f"{n:8}" for n in kinds.values())
          + f"{len(QUESTIONS):8}")
    for name, places in found.items():
        good = Counter(q[0] for q, p in zip(QUESTIONS, places) if p <= 5)
        print(f"{name:14}" + "".join(f"{good[k]:8}" for k in kinds)
              + f"{good.total():8}")
