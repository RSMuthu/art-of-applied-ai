"""Receipts, clear and blurred. The model reads them, and a sum finds its mistakes."""

from pages import look, receipt
from pydantic import BaseModel, ValidationError


class Receipt(BaseModel):
    shop: str
    lines: list[float]  # the amount at the end of each line
    total: float


def read(image):
    reply = look(image, "Read this receipt. `lines` are the amounts at the end of each "
                 "line, and `total` is the amount next to Total.", 200,
                 response_format=Receipt)
    try:
        return Receipt.model_validate_json(reply)
    except ValidationError:
        return None  # it has thought until its tokens were gone


def adds_up(form):
    return abs(sum(form.lines) - form.total) < 0.005


def check(form):
    if form is None:
        return "no answer, to a person"
    return "fits" if adds_up(form) else "doesn't add up, to a person"


if __name__ == "__main__":
    print(f"{'copy':8} {'on paper':>9} {'read':>9}   lines right   the sum says")
    for copy, width in (("clear", 336), ("blurred", 200)):
        for seed in range(1, 6):
            page, truth = receipt(seed)
            # A phone in a hurry: the picture is a bit crooked, and small.
            photo = page.image.rotate(2, fillcolor="white")
            form = read(photo.resize((width, width * 620 // 560)))
            total, read_lines = (f"{form.total:.2f}", form.lines) if form else ("-", [])
            right = sum(a == b for a, b in zip(read_lines, truth["lines"]))
            print(f"{copy:8} {truth['total']:9.2f} {total:>9}   {right:4} of 4      "
                  f"{check(form)}", flush=True)
