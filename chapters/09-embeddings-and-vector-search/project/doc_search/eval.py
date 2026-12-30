"""Recall@5 and MRR for three ways to cut a text: uv run python -m doc_search.eval"""

import json
from pathlib import Path

import numpy as np

from doc_search.core import chunk, documents, embed

QUESTIONS = json.loads(Path(__file__).with_name("questions.json").read_text())


def fixed(text, size, overlap):
    return [text[i:i + size] for i in range(0, len(text), size - overlap)]


def flat(text):
    return " ".join(text.split())


def ranks(scores, chunks, phrases):
    """The place of the first chunk with the phrase that answers the question."""
    for row, phrase in zip(scores, phrases):
        places = [n for n, i in enumerate(np.argsort(-row), 1) if phrase in chunks[i]]
        yield places[0] if places else float("inf")


def recall(ranks, k):
    return sum(r <= k for r in ranks) / len(ranks)


def mrr(ranks):
    """Mean reciprocal rank: 1 for first place, 1/2 for second, 1/3 for third."""
    return sum(1 / r for r in ranks) / len(ranks)


if __name__ == "__main__":
    texts = documents()
    questions, phrases = zip(*QUESTIONS)
    queries = np.array(embed(questions, "query"))
    print("chunks               how many   recall@1   recall@5    MRR")
    for name, cut in (("400 characters", lambda t: fixed(t, 400, 0)),
                      ("1,200, overlap 200", lambda t: fixed(t, 1200, 200)),
                      ("by structure", chunk)):
        chunks = [c for text in texts for c in cut(text)]
        scores = queries @ np.array(embed(chunks, "document")).T
        found = list(ranks(scores, [flat(c) for c in chunks], phrases))
        print(f"{name:20} {len(chunks):8} {recall(found, 1):10.0%} {recall(found, 5):10.0%}"
              f" {mrr(found):6.2f}", flush=True)
        for question, rank in zip(questions, found):
            if rank > 5:
                place = "cut in two" if rank == float("inf") else f"place {rank}"
                print(f"    {place}: {question}")
