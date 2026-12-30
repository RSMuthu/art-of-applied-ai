"""The second search depends on the first. Let the model decide what to look up."""

import runpy
import sys
import time
from pathlib import Path
from typing import Literal

from pydantic import BaseModel

sys.path.insert(0, str(Path(__file__).parent))
from handbook import ask, embed, load  # noqa: E402

hybrid = runpy.run_path(str(Path(__file__).with_name("03_hybrid.py")))
QUESTIONS = [
    ("The site manager in Lyon is away. In which city does the deputy work?", "Lisbon"),
    ("The site manager in Oslo is away. How many parking spaces are there at the "
     "deputy's own office?", "120"),
    ("The site manager in Cork is away. In which city does the deputy work?", "Lyon"),
    ("When do the doors open at the office where the ombudsperson works?", "7:00"),
    ("The site manager in Lisbon is away. When do the doors close at the deputy's "
     "own office?", "20:00"),
    ("Who does the payroll for Ireland, and how many parking spaces are there at the "
     "office this person runs?", "20"),
]


class Step(BaseModel):
    thought: str
    action: Literal["search", "answer"]
    text: str


def search(query, chunks, vectors, k=5):
    """Both searches from section 3. A name is a word, and needs the word search."""
    texts = [c["text"] for c in chunks]
    best = hybrid["fuse"](hybrid["ranked"](list(vectors @ embed([query], "query")[0])),
                          hybrid["ranked"](hybrid["bm25"](query, texts)))
    return "\n\n".join(texts[i] for i in best[:k])


def once(question, chunks, vectors):
    pages = search(question, chunks, vectors, k=10)
    return ask(f"{pages}\n\nAnswer in one sentence, using only the pages above: "
               f"{question}"), 1


def two_steps(question, chunks, vectors):
    """We know that there are two steps, so the model doesn't have to find that out."""
    first = search(question, chunks, vectors)
    name = ask(f"{first}\n\nQuestion: {question}\n\nWhich person do we have to look up "
               "to answer this? Reply with the full name only.", words=20)
    pages = first + "\n\n" + search(name, chunks, vectors)
    return ask(f"{pages}\n\nAnswer in one sentence, using only the pages above: "
               f"{question}"), 2


def agent(question, chunks, vectors, limit=5):
    notes, done = "", []
    for turn in range(1, limit + 1):
        step = Step.model_validate_json(ask(
            f"Question about the handbook of Kestrel Bikes: {question}\n\n"
            f"What you've found so far:\n{notes or 'nothing yet'}\n\n"
            "Do the notes answer the question? Then action is answer, with the answer "
            "in `text`. If something is missing, action is search, with one short "
            "query in `text`. If the notes name a person, search for the full name.",
            words=250, response_format=Step))
        if step.action == "answer":
            return step.text, turn - 1
        again = step.text in done  # small models like to walk in circles
        done.append(step.text)
        notes += f'\n--- search: "{step.text}"\n' + (
            "You've searched for that already. Try something else.\n" if again
            else search(step.text, chunks, vectors, k=3) + "\n")
    return f"gave up after: {' / '.join(done)}", limit


if __name__ == "__main__":
    chunks = load()
    vectors = embed([c["text"] for c in chunks], "document")
    for name, way in (("one search", once), ("two steps", two_steps),
                      ("agent", agent)):
        start, good, searches = time.perf_counter(), 0, 0
        for question, fact in QUESTIONS:
            text, used = way(question, chunks, vectors)
            good += fact in text
            searches += used
        seconds = (time.perf_counter() - start) / len(QUESTIONS)
        print(f"{name:11} {good} of {len(QUESTIONS)} right, {searches} searches, "
              f"{seconds:.1f} s for each question", flush=True)
    print(f"\n{QUESTIONS[2][0]}\nagent: {agent(QUESTIONS[2][0], chunks, vectors)[0]}")
