"""Same reader, same eight listings. Only the order that it gets is different."""

import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from pydantic import BaseModel, Field

sys.path.insert(0, str(Path(__file__).parent))
from trip import HOUSES, House, model, score  # noqa: E402


class FirstTry(BaseModel):
    """The names that came to mind first. Compare them with House in trip.py."""
    name: str
    sleeps: int = Field(description="how many people can sleep there")
    price: int = Field(description="euros for the weekend")
    cleaning: int = Field(description="euros for the final cleaning, 0 if included")
    dog: bool = Field(description="may a dog stay there from 11 to 13 June?")
    free: bool = Field(description="is it free from 11 to 13 June 2027?")


ASK = "Fill in the form for the house in this listing."
ORDERS = [("first try, the order at the end", FirstTry, "{listing}\n\n" + ASK),
          ("first try, the order at the start", FirstTry, ASK + "\n\n{listing}"),
          ("better names, the order at the end", House, "{listing}\n\n" + ASK),
          ("better names, the order at the start", House, ASK + "\n\n{listing}")]


def read_all(form, order):
    def read(path):
        filled = model().with_structured_output(form).invoke(
            order.format(listing=path.read_text()))
        return filled.model_copy(update={"name": path.stem})  # a wrong name is no fact
    with ThreadPoolExecutor(4) as pool:
        return list(pool.map(read, sorted(HOUSES.glob("*.md"))))


if __name__ == "__main__":
    for name, form, order in ORDERS:
        forms = read_all(form, order)
        print(f"{name:37} {sum(right for _, right in map(score, forms))} of 40",
              flush=True)
        for filled in forms:
            house, right = score(filled)
            if right < 5:
                facts = list(filled.model_dump(exclude={"name"}).values())
                print(f"    {house}: {facts}")
