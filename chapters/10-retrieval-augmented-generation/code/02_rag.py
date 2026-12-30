"""RAG in one page: find the right chunks, and answer only from them."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from handbook import ask, embed, load  # noqa: E402

PROMPT = """You answer employees of Kestrel Bikes. Use only the numbered pages.

{pages}

Question: {question}

Answer in one or two sentences, and end with the number of the page that says so, \
like this: [2]. If the pages don't answer the question, reply only: "I can't find \
that in the handbook."
"""


def find(question, chunks, vectors, k=5):
    scores = vectors @ embed([question], "query")[0]
    return [chunks[i] for i in (-scores).argsort()[:k]]


def answer(question, found):
    pages = "\n\n".join(f"[{n}] {c['text']}" for n, c in enumerate(found, 1))
    return ask(PROMPT.format(pages=pages, question=question))


if __name__ == "__main__":
    chunks = load()
    vectors = embed([c["text"] for c in chunks], "document")
    for question in ("Somebody stole my computer on the train.",
                     "How many vacation days do I get in France?",
                     "Can I bring my dog to the office?"):
        found = find(question, chunks, vectors)
        print(f"{question}\n  {answer(question, found)}")
        for n, chunk in enumerate(found[:3], 1):
            print(f"    [{n}] {chunk['id']}")
        print()
