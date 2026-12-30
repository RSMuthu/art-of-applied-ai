"""One worker brings a wrong number. Does anybody notice?"""

import re
import sys
from pathlib import Path

from pydantic import BaseModel

sys.path.insert(0, str(Path(__file__).parent))
from crew import DOCS, ask  # noqa: E402

WORKERS = {"the founder": ["newspaper-article.md"],
           "the customers": ["customers-2025.md", "reviews.md"],
           "the workshop": ["lease-workshop.md", "staff-list.md"]}
SOURCES = ["accounts-2025.md", "customers-2025.md", "staff-list.md", "reviews.md",
           "lease-workshop.md"]


class Question(BaseModel):
    question: str


class Answer(BaseModel):
    mentioned: bool
    quote: str
    answer: str


def research(topic, names):
    text = "\n\n".join(DOCS[name] for name in names)
    found = ask("worker", f"{text}\n\nWrite down four facts about {topic}, with "
                          "numbers. One line each, and nothing else.")
    lines = [re.sub(r"^\W*(\d+\.)?\s*", "", line) for line in found.splitlines()]
    return [line for line in lines if re.search(r"\d", line)]


def flat(text):
    return " ".join(re.sub(r"[|*]", " ", text).lower().split())


def numbers(text):
    """4.2 million and 4,200,000 are the same."""
    text = re.sub(r"(\d+)\.(\d) million", r"\g<1>\g<2>00000", text)
    return set(re.findall(r"\d+", text.replace(",", "")))


def check(claim, mine):
    """The critic turns the fact into a question, and asks the other documents."""
    question = ask("critic", f"{claim}\n\nTurn this fact into a question that asks for "
                             "its number.", form=Question).question
    for name in SOURCES:
        if name in mine:
            continue
        reply = ask("critic", f"{DOCS[name]}\n\nQuestion: {question}\nCan you answer "
                              "that from this document alone?", form=Answer)
        found = numbers(reply.answer)
        real = flat(reply.quote) and flat(reply.quote) in flat(DOCS[name])
        if reply.mentioned and real and found and not found & numbers(claim):
            return f"{name}: {' '.join(reply.quote.split())}"


def report(claims):
    return ask("lead", "Facts from your researchers:\n" + "\n".join(claims)
               + "\n\nWrite two sentences about the company: its sales, and its staff.")


if __name__ == "__main__":
    claims = {claim: names for topic, names in WORKERS.items()
              for claim in research(topic, names)}
    print(f"without a critic:\n  {report(claims).strip()}\n\nthe critic:")
    good = []
    for claim, names in claims.items():
        against = check(claim, names)
        if against:
            print(f"  {claim[:78]}\n    but {against[:76]}")
        else:
            good.append(claim)
    print(f"  {len(good)} of {len(claims)} facts stay")
    print(f"\nwith a critic:\n  {report(good).strip()}")
