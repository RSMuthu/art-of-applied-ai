"""Eight listings in one context, or a fresh context for each. Who reads better?"""

import sys
from pathlib import Path

from pydantic import BaseModel

sys.path.insert(0, str(Path(__file__).parent))
from trip import HOUSES, ORDER, RIGHT, House, fits, model, reviews, score  # noqa: E402


class Houses(BaseModel):
    houses: list[House]


def read(order, form, texts):
    reply = model().with_structured_output(form, include_raw=True).invoke(
        order + "\n\n".join(texts))
    return reply["parsed"], reply["raw"].usage_metadata["total_tokens"]


def one_call(texts):
    answer, tokens = read("Fill in the form for each house in these listings.\n\n",
                          Houses, texts)
    return answer.houses if answer else [], tokens


def eight_calls(texts):
    answers, tokens = zip(*(read(ORDER, House, [text]) for text in texts))
    return [answer for answer in answers if answer], sum(tokens)


if __name__ == "__main__":
    paths = sorted(HOUSES.glob("*.md"))
    short = [path.read_text() for path in paths]
    long = [text + "\n" + reviews(path.stem) for path, text in zip(paths, short)]
    print(f"{'':28}  read   right facts   tokens   what fits")
    for name, way, texts in (("one call", one_call, short),
                             ("one call, with the reviews", one_call, long),
                             ("eight calls, with the reviews", eight_calls, long)):
        houses, tokens = way(texts)
        seen = [house for house, _ in map(score, houses) if house]
        right = sum(n for _, n in map(score, houses))
        good = ", ".join(house.name for house in houses if fits(house))
        print(f"{name:29} {len(seen)} of 8 {right:5} of 40 {tokens:9,}   {good or '-'}",
              flush=True)
        if len(seen) < len(RIGHT):
            print(f"  it only knows: {', '.join(seen)}")
