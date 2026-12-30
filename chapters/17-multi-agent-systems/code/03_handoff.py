"""A mail goes from desk to desk, and the open wishes travel with it."""

import sys
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field

sys.path.insert(0, str(Path(__file__).parent))
from crew import ask, tokens  # noqa: E402

DESKS = {
    "workshop": "You decide about repairs. Trailers younger than two years are "
                "repaired for free, and you book a slot next week.",
    "accounts": "You decide about money. You pay up to 60 euros for a rental, if the "
                "customer had to wait for a repair.",
}
MAIL = """The hitch of my trailer broke, and I bought it four months ago. Can you repair
it? I also had to rent another one for the weekend, for 45 euros. I'd like that back."""


class Wish(BaseModel):
    wish: str
    desk: Literal["workshop", "accounts"]


class Wishes(BaseModel):
    wishes: list[Wish]


class Step(BaseModel):
    who_decides_this: Literal["workshop", "accounts"]
    answer: str = Field(description="if you decide it: what the customer gets, in one "
                                    "sentence")


def front_desk(mail):
    return ask("front", f"Mail: {mail}\n\nWrite down each wish in this mail, and its "
                        f"desk. The desks: {DESKS}", form=Wishes).wishes


def handle(mail, waiting, limit=6):
    file = []  # it travels along, and everybody adds a line
    while waiting:
        if len(file) == limit:
            return file + [f"{len(waiting)} still open: a person takes it"]
        case = waiting.pop(0)
        step = ask(case.desk, f"You are the {case.desk} of a bike company. "
                              f"{DESKS[case.desk]}\n\nMail: {mail}\n\nThe file so far:"
                              f"\n{file or 'empty'}\n\nLook only at this wish: "
                              f"{case.wish}",
                   form=Step)
        if step.who_decides_this == case.desk:
            file.append(f"{case.desk}, {case.wish}: {step.answer}")
        else:
            file.append(f"{case.desk}, {case.wish}: that's for the other desk")
            waiting.append(Wish(wish=case.wish, desk=step.who_decides_this))
    return file


if __name__ == "__main__":
    wishes = front_desk(MAIL)
    print("the front desk sorts the wishes", *handle(MAIL, list(wishes)), sep="\n  ")
    print(f"  ({tokens():,} tokens)\n")
    wrong = [Wish(wish=w.wish, desk="workshop") for w in wishes]
    print("somebody sends both to the workshop", *handle(MAIL, wrong), sep="\n  ")
