"""A lead splits the question, three workers read at the same time, the lead writes."""

import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from pydantic import BaseModel, Field

sys.path.insert(0, str(Path(__file__).parent))
from crew import DOCS, ask, seconds, tokens  # noqa: E402

QUESTION = """We make bikes, and we could buy Paju Trailers. What speaks for it, what
are the three largest risks, and what do we have to settle before we sign?"""


class Brief(BaseModel):
    topic: str
    find: str = Field(description="what this researcher has to find out, two sentences")
    documents: list[str] = Field(description="which documents to read")


class Split(BaseModel):
    briefs: list[Brief]


def split(question):
    plan = ask("lead", f"{question}\n\nThe documents: {', '.join(DOCS)}\n\nThree "
                       "researchers work for you, and they can't talk to each other. "
                       "Write a brief for each. Every document goes to exactly one of "
                       "them.", form=Split)
    return plan.briefs[:3]


def research(number, brief, briefs):
    texts = [f"{name}\n{DOCS[name]}" for name in brief.documents if name in DOCS]
    others = ", ".join(b.topic for b in briefs if b is not brief)
    return ask(f"worker {number}",
               "\n\n".join(texts) + f"\n\nThe question of the whole team: {QUESTION}\n"
               f"Your part: {brief.topic}. {brief.find}\nOthers look after: {others}.\n"
               "Write at most 8 findings, one line each, with the number that matters "
               "and the name of the document.")


def write(findings):
    return ask("lead", f"{QUESTION}\n\nWhat your researchers found:\n"
                       + "\n\n".join(findings) + "\n\nAnswer the question in at most "
                       "180 words. Give the document for each fact.")


if __name__ == "__main__":
    start = time.perf_counter()
    briefs = split(QUESTION)
    for n, brief in enumerate(briefs, 1):
        print(f"worker {n}: {brief.topic}\n  {', '.join(brief.documents)}")
    missing = set(DOCS) - {name for brief in briefs for name in brief.documents}
    print(f"nobody reads: {', '.join(sorted(missing)) or 'nothing, all is covered'}\n")
    with ThreadPoolExecutor(max_workers=3) as pool:
        findings = list(pool.map(lambda job: research(*job, briefs),
                                 enumerate(briefs, 1)))
    print(write(findings))
    print(f"\n{'':9} tokens")
    for who in ("lead", "worker 1", "worker 2", "worker 3"):
        print(f"{who:9} {tokens(who):6,}")
    print(f"{'together':9} {tokens():6,}, in {time.perf_counter() - start:.0f} s")
