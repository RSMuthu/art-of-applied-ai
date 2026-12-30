"""One prompt for every kind of mail, or a router and a small prompt for each kind?"""

import re
import sys
from pathlib import Path
from typing import Literal

from pydantic import BaseModel

sys.path.insert(0, str(Path(__file__).parent))
from llm import ask, used  # noqa: E402
from mails import MAILS  # noqa: E402

KINDS = ("- invoice: it asks for a payment for the first time, and has an IBAN\n"
         "- reminder: an invoice from before hasn't been paid\n"
         "- question: somebody wants an answer from us\n"
         "- other: anything else, such as advertising\n")
ABOUT = {  # what to write down for each kind
    "invoice": "the invoice number, and the invoice total as a number",
    "reminder": "the number of the invoice that's still open",
    "question": "the invoice number, if the mail names one"}


class Kind(BaseModel):
    kind: Literal["invoice", "reminder", "question", "other"]


class Details(BaseModel):
    number: str
    total: float


class Everything(Kind, Details):
    pass


def one_prompt(mail):
    return ask(f"{mail}\n\nWhat kind of mail is this?\n{KINDS}\nThen write down:\n"
               + "\n".join(f"- for a {k}: {what}" for k, what in ABOUT.items())
               + '\nIf there is none, write "" and 0.', Everything)


def router(mail):
    kind = ask(f"{mail}\n\nWhat kind of mail is this?\n{KINDS}", Kind).kind
    if kind == "other":
        return Everything(kind=kind, number="", total=0)  # no second call
    details = ask(f"{mail}\n\nWrite down {ABOUT[kind]}. If there is none, write "
                  '"" and 0.', Details)
    return Everything(kind=kind, **details.model_dump())


def right(got, kind, mail, truth):
    if got.kind != kind:
        return False
    if kind == "invoice":
        return got.number == truth[1] and got.total == truth[4]
    known = re.search(r"invoice ([A-Z]+-\d+|\d+/\d+)", mail)
    return got.number == (known[1] if known else "")


if __name__ == "__main__":
    print("way          right kind   all right   calls   tokens")
    for way in (one_prompt, router):
        used.update(calls=0, tokens=0)
        kinds = good = 0
        for kind, mail, truth in MAILS:
            got = way(mail)
            kinds += got.kind == kind
            good += right(got, kind, mail, truth)
        print(f"{way.__name__.replace('_', ' '):12} {kinds:10} {good:11} "
              f"{used['calls']:7} {used['tokens']:8,}")
