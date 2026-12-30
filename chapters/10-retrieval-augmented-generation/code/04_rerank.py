"""A second look: the language model reads each candidate next to the question."""

import math
import os
import runpy
import sys
import time
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).parent))
from handbook import MODEL, embed, load, parts  # noqa: E402
from questions import QUESTIONS, place  # noqa: E402

search = runpy.run_path(str(Path(__file__).with_name("03_hybrid.py")))
OLLAMA = os.getenv("OLLAMA_API_BASE", "http://localhost:11434")


def relevance(question, text):
    """How likely is the word "yes"? We never let the model write more than that."""
    body = {"model": MODEL.split("/")[-1], "stream": False, "logprobs": True,
            "top_logprobs": 10, "options": {"temperature": 0, "num_predict": 1,
                                            "num_ctx": 8192},
            "messages": [{"role": "user", "content":
                          f"Page:\n{text}\n\nQuestion of an employee: {question}\n\n"
                          "Does the page answer the question? Reply with yes or no."}]}
    reply = httpx.post(f"{OLLAMA}/api/chat", json=body, timeout=120)
    odds = {"yes": 0.0, "no": 0.0}
    for t in reply.raise_for_status().json()["logprobs"][0]["top_logprobs"]:
        word = t["token"].strip().lower()
        if word in odds:
            odds[word] += math.exp(t["logprob"])
    return odds["yes"] / (odds["yes"] + odds["no"] or 1)


def rerank(question, candidates, texts):
    return sorted(candidates, key=lambda i: -relevance(question, texts[i]))


if __name__ == "__main__":
    chunks = load() + parts()
    texts, ids = [c["text"] for c in chunks], [c["id"] for c in chunks]
    vectors = embed(texts, "document")
    asked = embed([q[1] for q in QUESTIONS], "query")
    before, after, seconds = [], [], 0
    for question, vector in zip(QUESTIONS, asked):
        short = search["fuse"](search["ranked"](list(vectors @ vector)),
                               search["ranked"](search["bm25"](question[1], texts)))
        before.append(place([ids[i] for i in short], question))
        start = time.perf_counter()
        order = rerank(question[1], short, texts)
        after.append(place([ids[i] for i in order], question))
        seconds += time.perf_counter() - start
    for name, places in (("before", before), ("after", after)):
        print(f"{name:7} first place {sum(p == 1 for p in places):2}   first three "
              f"{sum(p <= 3 for p in places):2}   on the shortlist "
              f"{sum(p < 999 for p in places):2}   of {len(places)}")
    print(f"{seconds / len(QUESTIONS):.1f} s more for each question")
    for q, b, a in zip(QUESTIONS, before, after):
        if a > b:
            print(f"  worse, {b} -> {a}: {q[1]}")
