"""One call writes, a check reads it, and the notes go back. Until it's good."""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from llm import ask  # noqa: E402

CASES = [("RT-2041", "the sum should be 309.40, and it says 319.40"),
         ("2026/118", "there's no VAT number on it"),
         ("CR-77", "it's addressed to Kestrel Cycles, and we're Kestrel Bikes"),
         ("VD-5530", "we got 2 pallets, and it says 3"),
         ("88-A", "the deposit of 100.00 was forgotten"),
         ("N-0932", "the IBAN has a wrong check digit"),
         ("MZ-311", "the order number is missing"),
         ("KL-12", "we've already paid it on 2 June")]
SORRY = re.compile(r"unfortunately|apologi[sz]e|sorry|regret", re.I)


def notes(mail, number):
    """For each problem two notes: what's wrong, and what to change."""
    found = []
    if (n := len(mail.split())) > 60:
        found.append(("It's too long.",
                      f"It has {n} words, and 60 is the limit. Cut a sentence."))
    if number not in mail:
        found.append(("A number is missing.", f"Name the invoice, {number}."))
    if "10 July" not in mail:
        found.append(("The date is missing.", "Say that we need it until 10 July."))
    found += [("Don't apologise.", f'Take out "{word}", it\'s their mistake.')
              for word in SORRY.findall(mail)]
    found += [("There's a gap in it.", f'Take out "{gap}", nobody fills that in.')
              for gap in re.findall(r"\[.*?\]", mail)]
    return found


def write(number, reason, last="", found=()):
    prompt = (f"Write a mail to a supplier. We can't pay invoice {number}, because "
              f"{reason}. Ask for a corrected one until 10 July. Friendly, at most "
              "60 words, no apology, signed by Accounts, Kestrel Bikes. Reply with "
              "the text only.")
    if found:
        prompt += (f"\n\nThis was your last version:\n{last}\n\nWrite it again with "
                   "these changes:\n" + "\n".join(f"- {note}" for note in found))
    return ask(prompt)


if __name__ == "__main__":
    tries, lines = 4, []
    for kind, name in enumerate(("what's wrong", "what to change")):
        good = [0] * tries
        for number, reason in CASES:
            mail, found = "", []
            for n in range(tries):
                mail = write(number, reason, mail, [note[kind] for note in found])
                found = notes(mail, number)
                if not found:
                    good[n:] = [g + 1 for g in good[n:]]
                    break
                if kind == 1:
                    print(f"{number}, version {n + 1}", flush=True)
                    print("\n".join(f"  {note[kind]}" for note in found))
        lines.append(f"{name:16}" + "".join(f"{g:4}" for g in good))
    print(f"\n{'good, of ' + str(len(CASES)):16}  v1  v2  v3  v4")
    print("\n".join(lines))
