"""What the snippets in this chapter share: a model, eight houses, and our wishes."""

import logging
import os
import random
import warnings
from pathlib import Path

from pydantic import BaseModel, Field

warnings.filterwarnings("ignore")
logging.disable(logging.WARNING)
from langchain.chat_models import init_chat_model  # noqa: E402

MODEL = os.getenv("COURSE_MODEL", "ollama_chat/llama3.1:8b")
HOUSES = Path(__file__).parents[1] / "project" / "houses"
WISHES = ("We're twelve people and a dog. We need a house from 11 to 13 June 2027, for "
          "at most 1,500 euros, and that has to include the final cleaning.")


class House(BaseModel):
    name: str
    beds: int = Field(description="how many people can sleep there")
    price: int = Field(description="euros for the weekend")
    cleaning_costs: int = Field(description="euros on top of the price, or 0")
    dogs_in_june: bool = Field(description="may a dog stay there in June?")
    free: bool = Field(description="is nobody else there from 11 to 13 June 2027?")


ORDER = "Fill in the form for the house in this listing.\n\n"
RIGHT = {  # read by a person, in the order of the form
    "boathouse": (10, 1050, 100, True, True), "castle": (20, 2400, 0, False, True),
    "farmhouse": (14, 1250, 120, True, True),
    "forest-lodge": (12, 1180, 90, False, True),
    "lake-house": (12, 1350, 280, True, True), "lighthouse": (8, 980, 0, True, True),
    "mountain-hut": (16, 900, 60, True, False), "old-mill": (13, 1420, 0, True, False)}


def fits(house):
    """Four rules, and Python applies them. No model is asked to do sums."""
    return (house.beds >= 12 and house.price + house.cleaning_costs <= 1500
            and house.dogs_in_june and house.free)


def score(form):
    """Which house is it, and how many of its five facts are right?"""
    name = form.name.lower().replace(" ", "-")
    house = next((key for key in RIGHT if key in name), None)
    facts = list(form.model_dump(exclude={"name"}).values())
    return house, sum(a == b for a, b in zip(facts, RIGHT.get(house, ())))


def model(name=MODEL):
    """LiteLLM writes ollama_chat/llama3.1:8b, and LangChain ollama:llama3.1:8b."""
    provider, name = name.split("/", 1)
    # Without a limit, a small model sometimes writes until somebody stops it.
    local = ({"num_ctx": 8192, "num_predict": 1000} if provider.startswith("ollama")
             else {"max_tokens": 1000})
    return init_chat_model(name, model_provider=provider.removesuffix("_chat"),
                           temperature=0, **local)


def reviews(house):
    """A hundred guests have written something. None of it helps us to choose."""
    dice = random.Random(house)
    said = ("What a weekend!", "We'll be back.", "The kids didn't want to go home.",
            "Great kitchen.", "Slept like a stone.", "The coffee could be better.",
            "Rain for two days, and we still loved it.", "Bring warm socks.")
    return "## What our guests say\n\n" + "\n".join(
        f"{dice.randrange(1, 29)} {dice.choice(['May', 'July', 'August'])} "
        f"{dice.randrange(2019, 2027)}, {dice.randrange(3, 6)} of 5 stars: "
        f"{dice.choice(said)}" for _ in range(100))


def tokens(messages):
    return sum(m.usage_metadata["total_tokens"] for m in messages
               if getattr(m, "usage_metadata", None))
