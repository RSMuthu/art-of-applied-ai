"""The index was made with one model, and the query with another."""

import sys
from pathlib import Path

import numpy as np
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer

HERE = Path(__file__).resolve()
sys.path[:0] = [str(HERE.parent), str(HERE.parents[1] / "project")]
from doc_search.core import documents  # noqa: E402
from embed import embed  # noqa: E402


def paragraphs():
    for document in documents():
        for text in document.split("\n\n"):
            if len(text) > 100 and text[0].isalpha():
                yield text


def old_model(texts, size=768):
    """Another way to get 768 numbers: word counts, squeezed (chapter 2)."""
    counts = TfidfVectorizer(sublinear_tf=True)
    squeeze = TruncatedSVD(size, random_state=0)
    index = squeeze.fit_transform(counts.fit_transform(texts))
    index /= np.linalg.norm(index, axis=1, keepdims=True)

    def query(texts):
        vectors = squeeze.transform(counts.transform(texts))
        return vectors / np.linalg.norm(vectors, axis=1, keepdims=True)
    return index, query


if __name__ == "__main__":
    texts = list(paragraphs())
    # The query is the first half of a paragraph. The right hit is that paragraph.
    picked = range(0, len(texts), len(texts) // 40)
    halves = [texts[i][:len(texts[i]) // 2] for i in picked]
    old_index, old_query = old_model(texts, size=min(768, len(texts) - 1))
    size = old_index.shape[1]
    new_index = embed(texts)[:, :size]
    new_query = embed(halves, kind="search_query")[:, :size]
    print(f"{len(texts)} paragraphs, {len(halves)} queries, {size} numbers per vector")
    for name, index, queries in (("old index, old query", old_index, old_query(halves)),
                                 ("new index, new query", new_index, new_query),
                                 ("old index, new query", old_index, new_query)):
        found = np.argsort(-(queries @ index.T), axis=1)[:, 0]
        right = sum(int(f == i) for f, i in zip(found, picked))
        print(f"{name}   {right / len(halves):4.0%} right")
