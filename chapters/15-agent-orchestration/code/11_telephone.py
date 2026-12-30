"""Five model calls rewrite a message. Does it still say what Ines wanted to know?"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from trip import HOUSES, ORDER, House, fits, model  # noqa: E402

LISTINGS = [(HOUSES / f"{h}.md").read_text() for h in ("farmhouse", "lake-house")]
QUESTION = ("Which of these two houses can we take, with twelve people and a dog, for "
            "at most 1,500 euros with the final cleaning: the farmhouse or the lake "
            "house?")
JOBS = ("Write a first draft from these listings.",
         "Add what's special about the house and the place.",
         "Make it warmer, so that everybody is looking forward to it.",
         "Add an idea for the Saturday evening.",
         "Shorten it to 60 words.")


def pass_on(again):
    """again: each call also gets the question and the listings, not only a text."""
    task = "\n\n".join([f"Our question: {QUESTION}", *LISTINGS])
    text = ""
    for job in JOBS:
        seen = [task, text] if again or not text else [text]
        text = model().invoke("\n\n---\n\n".join(filter(None, seen)) +
                              f"\n\n---\n\n{job} Only write the message.").text
    return text


def around():
    """The facts come from the forms, and the program prints them."""
    lines, nice = [], ""
    for listing in LISTINGS:
        house = model().with_structured_output(House).invoke(ORDER + listing)
        total = house.price + house.cleaning_costs
        answer = "yes" if fits(house) else "no "
        lines.append(f"{answer}  {house.name}: {house.beds} beds, "
                     f"{total:,} euros with cleaning, "
                     f"dogs: {house.dogs_in_june}")
        if fits(house):
            nice = model().invoke(f"{listing}\n\nWrite one friendly sentence that "
                                  "lets us look forward to the Saturday evening there.").text
    return "\n".join([*lines, nice])


if __name__ == "__main__":
    print(f"each call gets only the last text\n{pass_on(False).strip()}\n", flush=True)
    print("each call gets the question and the listings, too\n"
          f"{pass_on(True).strip()}\n", flush=True)
    print(f"the program carries the facts\n{around()}")
