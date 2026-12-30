"""Questions about a handbook: who may read what, two searches, and a checked quote."""

import hashlib
import math
import os
import re
from collections import Counter
from datetime import date
from pathlib import Path

import httpx
import numpy as np
from pydantic import BaseModel
from rank_bm25 import BM25Plus

os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
import litellm  # noqa: E402

HANDBOOK = Path(os.getenv("POLICY_HANDBOOK", Path(__file__).parents[1] / "handbook"))
MODEL = os.getenv("COURSE_MODEL", "ollama_chat/llama3.1:8b")
EMBED = os.getenv("COURSE_EMBED", "ollama/nomic-embed-text")
OLLAMA = os.getenv("OLLAMA_API_BASE", "http://localhost:11434")
NOT_FOUND = "I can't find that in the handbook."
ENOUGH = 0.4  # chosen with our 39 questions, so choose your own with yours


def embed(texts, kind):
    reply = litellm.embedding(model=EMBED, timeout=300,
                              input=[f"search_{kind}: {t}" for t in texts])
    vectors = np.array([d["embedding"] for d in reply.data])
    return vectors / np.linalg.norm(vectors, axis=1, keepdims=True)


def chat(prompt, **more):
    reply = litellm.completion(
        model=MODEL, temperature=0, max_tokens=300, timeout=120, num_ctx=8192,
        messages=[{"role": "user", "content": prompt}], **more)
    return reply.choices[0].message.content


def words(text):
    return re.findall(r"[a-z0-9]+(?:-[0-9]+)?", text.lower())


def read(path):
    """One file: its header, and a chunk for each heading."""
    head, body = path.read_text().split("---\n", 2)[1:]
    meta = dict(line.split(": ", 1) for line in head.strip().splitlines())
    if missing := {"title", "access", "valid_from", "valid_to"} - meta.keys():
        raise ValueError(f"{path.name} has no {', '.join(sorted(missing))}")
    for part in re.split(r"^## ", body, flags=re.M)[1:]:
        name, text = part.split("\n", 1)
        yield meta | {"source": f"{path.stem}#{name}",
                      "text": f"{meta['title']} > {name}\n{text.strip()}"}


class Index:
    # ponytail: everything in memory, use a vector database past ~100,000 chunks
    def __init__(self, folder=HANDBOOK):
        self.folder, self.stamp, self.known = folder, None, {}

    def refresh(self):
        """Read the files again if one has changed. Embed only texts that are new."""
        files = sorted(self.folder.glob("*.md"))
        stamp = [(p.name, p.stat().st_mtime_ns) for p in files]
        if stamp == self.stamp:
            return
        chunks = [c for path in files for c in read(path)]
        keys = [hashlib.sha256(c["text"].encode()).hexdigest() for c in chunks]
        new = {k: c["text"] for k, c in zip(keys, chunks) if k not in self.known}
        if new:
            self.known |= dict(zip(new, embed(list(new.values()), "document")))
        self.known = {k: self.known[k] for k in keys}
        self.chunks, self.vectors = chunks, np.array([self.known[k] for k in keys])
        self.stamp = stamp

    def search(self, question, groups, today=None, top=10):
        """The best chunks that this user may read, and that are valid today."""
        self.refresh()
        today = today or date.today().isoformat()
        may = [i for i, c in enumerate(self.chunks) if c["access"] in groups
               and c["valid_from"] <= today <= c["valid_to"]]  # "open" sorts last
        if not may:
            return []
        meaning = self.vectors[may] @ embed([question], "query")[0]
        exact = BM25Plus([words(self.chunks[i]["text"]) for i in may], delta=0
                         ).get_scores(words(question))
        points = Counter()
        for scores in (meaning, exact):
            for n, i in enumerate(np.argsort(-scores, kind="stable")[:top], 1):
                if scores[i] > 0:
                    points[may[i]] += 1 / (60 + n)
        return [self.chunks[i] for i, _ in points.most_common(top)]


def relevance(question, text):
    """How likely is "yes"? One token for each page, read from the model's odds."""
    body = {"model": MODEL.split("/")[-1], "stream": False, "logprobs": True,
            "top_logprobs": 10,
            "options": {"temperature": 0, "num_predict": 1, "num_ctx": 8192},
            "messages": [{"role": "user", "content":
                          f"Page:\n{text}\n\nQuestion of an employee: {question}\n\n"
                          "Does the page answer the question? Reply with yes or no."}]}
    reply = httpx.post(f"{OLLAMA}/api/chat", json=body, timeout=120).raise_for_status()
    odds = Counter()
    for t in reply.json()["logprobs"][0]["top_logprobs"]:
        odds[t["token"].strip().lower()] += math.exp(t["logprob"])
    return odds["yes"] / (odds["yes"] + odds["no"] or 1)


def rerank(question, chunks):
    # ponytail: only works with Ollama, use a cross-encoder for more than ~10 pages
    return sorted(chunks, key=lambda c: -relevance(question, c["text"]))


def standalone(question, history):
    """Turn "And in Spain?" into a question that a search can use."""
    if not history:
        return question
    talk = "\n".join(history[-6:])
    return chat(f"{talk}\nEmployee: {question}\n\nWhat does the employee want to know "
                "from the handbook? Write it as one full question, with every name, "
                "place and code that somebody needs who only sees your question. Reply "
                "with the question only.").strip()


class Reply(BaseModel):
    quote: str
    answer: str
    page: int


def flat(text):
    return " ".join(re.sub(r"[|*]", " ", text).lower().split())


def answer(index, question, groups, history=(), today=None, pages=4):
    """An answer with a source, if its quote is on the page and fits the question."""
    question = standalone(question, history)
    found = rerank(question, index.search(question, groups, today))[:pages]
    nothing = {"answer": NOT_FOUND, "source": None, "quote": None, "question": question}
    if not found:
        return nothing
    text = "\n\n".join(f"[{n}] {c['text']}" for n, c in enumerate(found, 1))
    reply = Reply.model_validate_json(chat(
        f"You answer employees of Kestrel Bikes. Use only the numbered pages.\n\n{text}"
        f"\n\nQuestion: {question}\n\nFirst copy the sentence or the table row that "
        "answers it into `quote`, word for word. Then write an answer in one or two "
        "sentences, and the number of the page. If no page answers the question, "
        "reply with page 0 and an empty quote.", response_format=Reply))
    if not 1 <= reply.page <= len(found) or not reply.quote.strip():
        return nothing
    page = found[reply.page - 1]
    if flat(reply.quote).strip(" .") not in flat(page["text"]):
        return nothing | {"rejected": reply.answer}
    if relevance(question, f"{reply.quote}\n\nAnswer: {reply.answer}") < ENOUGH:
        return nothing | {"rejected": reply.answer}
    return {"answer": reply.answer, "source": page["source"], "quote": reply.quote,
            "question": question}
