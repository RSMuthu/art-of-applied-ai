"""Three researchers choose what to read. Do they choose the same?"""

import sys
from collections import Counter
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, create_model

sys.path.insert(0, str(Path(__file__).parent))
from crew import DOCS, ask  # noqa: E402

VAGUE = ["Find out whether the company is doing well.",
         "Find out what the risks are.",
         "Find out what we have to know before we buy it."]
SCOPED = ["You look after the money: accounts, bank and stock.",
          "You look after the law: contracts, claims and rights.",
          "You look after people and products: staff, quality and what customers say."]


LISTING = "\n".join(f"{name}: {text.splitlines()[0]}" for name, text in DOCS.items())


class Choice(BaseModel):
    documents: list[str]


def choose(brief, others):
    """The worker says what it wants to read."""
    more = ("Your colleagues do the rest. Leave these parts to them:\n"
            + "\n".join(others)) if others else "Two colleagues do research, too."
    return ask("worker", f"We want to buy a company. {brief} {more}\n\n{LISTING}\n\n"
                         "Which of these documents do you read?", form=Choice).documents


def deal(briefs):
    """The lead says for each document who reads it. No field can be left out."""
    Reader = Literal["A", "B", "C"]
    Plan = create_model("Plan", **{name: (Reader, ...) for name in DOCS})
    who = "\n".join(f"{letter}: {brief}" for letter, brief in zip("ABC", briefs))
    return ask("lead", f"We want to buy a company. Three colleagues read for us.\n{who}"
                       f"\n\n{LISTING}\n\nWho reads which document?", form=Plan)


def show(name, read):
    texts = sum(len(DOCS[doc].split()) * n for doc, n in read.items())
    thrice = sum(n == 3 for n in read.values())
    print(f"{name}\n  {read.total()} documents read, {len(read)} different ones, "
          f"{texts:,} words\n  read by all three: {thrice}, by nobody: "
          f"{len(DOCS) - len(read)}", flush=True)


if __name__ == "__main__":
    for name, briefs, tell in (("vague briefs", VAGUE, False),
                               ("one area for each, and they know the others", SCOPED,
                                True)):
        read = Counter()
        for brief in briefs:
            others = [b for b in briefs if b != brief] if tell else []
            read.update(set(choose(brief, others)) & set(DOCS))
        show(name, read)
    plan = deal(SCOPED).model_dump()
    show("the lead gives each document to one of them", Counter(plan.keys()))
    for letter in "ABC":
        print(f"  {letter}: {', '.join(d for d, who in plan.items() if who == letter)}")
