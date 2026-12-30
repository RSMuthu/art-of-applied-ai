"""People leave the text before a model or a log sees it, and come back at the end."""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from office import CLIENTS, ask  # noqa: E402

PATTERNS = {"MAIL": r"[\w.+-]+@[\w-]+\.[\w.]*\w", "TAX": r"\b\d{2} \d{3} \d{3}\b",
            "IBAN": r"\b[A-Z]{2}\d{2}(?: ?\d{4}){3,7}(?: ?\d{1,3})?\b"}
LETTER = """Hello Ines, this is Dana Marsh, tax number 41 872 330. Please send the
refund to FI21 1234 5600 0007 85 from now on. My son Leo has been ill since March, so I
can't work much. Do I have to tell you? Write to dana@marsh.example. Dana Marsh"""


def hide(text, names):
    """The text with marks for people, and the table that brings them back."""
    table = {}

    def swap(kind):
        def mark(match):
            value = match.group()
            return table.setdefault(value, f"[{kind}_{len(table) + 1}]")
        return mark

    for name in names:
        text = re.sub(rf"\b{re.escape(name)}\b", swap("CLIENT"), text)
    for kind, pattern in PATTERNS.items():
        text = re.sub(pattern, swap(kind), text)
    return text, table


def bring_back(text, table):
    for value, mark in table.items():
        text = text.replace(mark, value)
    return text


if __name__ == "__main__":
    hidden, table = hide(LETTER, CLIENTS)
    print(f"--- the model and the log see\n{hidden}\n")
    answer = ask(f"Confirm the change to this client in two sentences. Use their name "
                 f"and the account. Keep words in square brackets as they are.\n\n"
                 f"{hidden}").content
    print(f"--- the model writes\n{answer}\n")
    print(f"--- Ines reads\n{bring_back(answer, table)}")
