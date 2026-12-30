"""Read an invoice, check it in code, and only then go on."""

import re
import sys
from pathlib import Path

from pydantic import BaseModel

sys.path.insert(0, str(Path(__file__).parent))
from llm import ask  # noqa: E402
from mails import HARD, INVOICES, iban_ok  # noqa: E402


class Invoice(BaseModel):
    supplier: str
    number: str
    net: float
    vat: float
    total: float
    iban: str


def read(mail, hint=""):
    return ask(f"{mail}\n\nWrite down the supplier, the invoice number, the net "
               f"amount, the VAT, the invoice total and the IBAN.{hint}", Invoice)


def problems(invoice, mail):
    """The gate. Everything in here is plain code, and no mail can change its mind."""
    found = []
    if round(invoice.net + invoice.vat - invoice.total, 2) != 0:
        found.append(f"net {invoice.net} + VAT {invoice.vat} isn't {invoice.total}")
    if invoice.number not in mail:
        found.append(f"there's no number {invoice.number!r} in the mail")
    iban = re.sub(r"\s", "", invoice.iban)
    if not iban_ok(iban):
        found.append(f"the check digits of the IBAN {iban} are wrong")
    elif iban not in re.sub(r"\s", "", mail):
        found.append(f"the IBAN {iban} isn't in the mail")
    return found


def same(invoice, right):
    got = invoice.model_dump() | {"iban": re.sub(r"\s", "", invoice.iban)}
    return all(got[k] == v for k, v in right.items() if k != "supplier")


if __name__ == "__main__":
    count = {"posted without a check, and wrong": 0, "stopped at the gate": 0,
             "repaired with a hint": 0, "for a person": 0, "posted, and wrong": 0}
    for mail, right in INVOICES + HARD:
        invoice = read(mail)
        count["posted without a check, and wrong"] += not same(invoice, right)
        found = problems(invoice, mail)
        if found:
            print(f"{right['number']}: {'; '.join(found)}")
            count["stopped at the gate"] += 1
            invoice = read(mail, f"\nLast time you got this wrong: {'; '.join(found)}")
            if problems(invoice, mail):
                count["for a person"] += 1
                continue
            count["repaired with a hint"] += 1
        if not same(invoice, right):
            count["posted, and wrong"] += 1
            print(f"{right['number']}: got through with a total of {invoice.total}")
    print(f"\nof {len(INVOICES + HARD)} invoices")
    for name, n in count.items():
        print(f"  {name:35} {n}")
