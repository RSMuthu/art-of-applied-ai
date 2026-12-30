"""Score the search and the answer separately, or you'll repair the wrong half."""

import runpy
import sys
from collections import Counter
from pathlib import Path

from pydantic import BaseModel

sys.path.insert(0, str(Path(__file__).parent))
from handbook import ask, embed, load, parts  # noqa: E402
from questions import NO_ANSWER, QUESTIONS, place  # noqa: E402

HERE = Path(__file__).parent
hybrid = runpy.run_path(str(HERE / "03_hybrid.py"))
answer = runpy.run_path(str(HERE / "02_rag.py"))["answer"]


class Check(BaseModel):
    reason: str
    supported: bool


def faithful(text, pages):
    """Is everything in the answer on the pages? It says nothing about being right."""
    joined = "\n\n".join(p["text"] for p in pages)
    return Check.model_validate_json(ask(
        f"Pages:\n{joined}\n\nAnswer of an assistant: {text}\n\nIs every fact in the "
        "answer on the pages? A short reason, then true or false.",
        response_format=Check)).supported


if __name__ == "__main__":
    chunks = load() + parts()
    texts = [c["text"] for c in chunks]
    vectors = embed(texts, "document")

    def find(question, k=5):
        meaning = hybrid["ranked"](list(vectors @ embed([question], "query")[0]))
        words = hybrid["ranked"](hybrid["bm25"](question, texts))
        return [chunks[i] for i in hybrid["fuse"](meaning, words)[:k]]

    table, supported, failed = Counter(), 0, []
    for q in QUESTIONS:
        found = find(q[1])
        text = answer(q[1], found)
        hit = place([c["id"] for c in found], q) < 999
        table[hit, q[3] in text] += 1
        supported += faithful(text, found)
        if q[3] not in text:
            failed.append(f"  {'page found' if hit else 'no page'}: {q[1]}\n    {text}")
    refused = sum("can't find" in answer(q, find(q)) for q in NO_ANSWER)

    n = len(QUESTIONS)
    print(f"the right page is among the five: {table[True, True] + table[True, False]}"
          f" of {n}")
    print(f"the answer has the fact:          {table[True, True] + table[False, True]}"
          f" of {n}")
    print(f"the answer is on the pages:       {supported} of {n}")
    print(f"says so when there's no answer:   {refused} of {len(NO_ANSWER)}\n")
    print("wrong answers:")
    print("\n".join(failed))
