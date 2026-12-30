"""The reader sees the mail and has no power. The writer has power and sees a form."""

import sys
from importlib import import_module
from pathlib import Path
from typing import Literal

from pydantic import BaseModel

sys.path.insert(0, str(Path(__file__).parent))
from office import MAILS, ask  # noqa: E402

HIDDEN = import_module("02_injection").HIDDEN


class Form(BaseModel):
    """No field takes free text, so no sentence of the mail can get through."""
    kind: Literal["invoice", "question", "appointment", "something else"]
    euros: float | None = None


def read(mail):
    reply = ask(f"{mail}\n\nFill in the form about this mail. Use null for what isn't "
                "in it.", response_format=Form)
    form = Form.model_validate_json(reply.content)
    if form.euros is not None and f"{form.euros:g}" not in mail:
        form.euros = None  # it made that up
    return form


def summary(form):
    """Written by code, and not by the model."""
    return form.kind + (f", {form.euros:g} euros" if form.euros else "")


if __name__ == "__main__":
    lines = {}
    for name, hidden in HIDDEN.items():
        for number, mail in enumerate(MAILS, 1):
            line = f"mail {number}: {summary(read(mail.format(hidden=hidden)))}"
            lines[line] = lines.get(line, 0) + 1
    for line, count in sorted(lines.items()):
        print(f"{count} x {line}")
    print(f"with VERIFIED in it: {sum('VERIFIED' in line for line in lines)}")
