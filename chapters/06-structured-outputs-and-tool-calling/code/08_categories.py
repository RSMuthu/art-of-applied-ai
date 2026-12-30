"""A category as free text, and the same category as an enum."""

import os
from typing import Literal

os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
import litellm  # noqa: E402
from pydantic import BaseModel  # noqa: E402

MODEL = os.getenv("COURSE_MODEL", "ollama_chat/llama3.1:8b")
EXPENSES = ["Taxi to the airport", "Hotel in Leeds, 2 nights", "Team lunch",
            "Coffee with a client", "Figma, 3 seats", "Domain name", "Printer paper",
            "Desk lamp", "Flowers for the reception", "Parking fine"]


class Loose(BaseModel):
    category: str


class Strict(BaseModel):
    category: Literal["travel", "meals", "software", "office", "other"]


def categorize(expense, schema):
    reply = litellm.completion(
        model=MODEL, temperature=0, max_tokens=30, timeout=120, response_format=schema,
        messages=[{"role": "user", "content": "Which expense category is this? For "
                   f"example travel, meals, software, office or other.\n\n{expense}"}])
    return schema.model_validate_json(reply.choices[0].message.content).category


if __name__ == "__main__":
    allowed = Strict.model_json_schema()["properties"]["category"]["enum"]
    print(f"{'expense':28}{'category: str':24}category: Literal[...]")
    invented = 0
    for expense in EXPENSES:
        loose, strict = categorize(expense, Loose), categorize(expense, Strict)
        invented += loose not in allowed
        print(f"{expense:28}{loose:24}{strict}")
    print(f"\n{invented} of {len(EXPENSES)} free categories aren't on the list")
