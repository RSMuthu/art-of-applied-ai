"""Let the model decide what's worth remembering, one message at a time."""

import os
import re
import sys
from pathlib import Path
from typing import Literal

os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
import litellm  # noqa: E402
from pydantic import BaseModel  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
from conversation import TURNS  # noqa: E402

MODEL = os.getenv("COURSE_MODEL", "ollama_chat/llama3.1:8b")
PROMPT = """Decide what to store about the user of an invoicing assistant.
Store lasting facts and wishes. A single invoice is not a lasting fact.
key is what the fact is about, or "nothing". fact is one short sentence.

Hi, I'm Lee and I live in Ghent. -> {"key": "name", "fact": "The user is Lee, from Ghent."}
Invoice 12 to Moss for 80 euros. -> {"key": "nothing", "fact": ""}

Message: """


class Note(BaseModel):
    key: Literal["name", "answer_style", "client", "payment_terms", "reminders",
                 "tax_number", "nothing"]
    fact: str


def note(message):
    reply = litellm.completion(
        model=MODEL, temperature=0, max_tokens=80, timeout=120, response_format=Note,
        messages=[{"role": "user", "content": PROMPT + message}])
    return Note.model_validate_json(reply.choices[0].message.content)


def invented(fact, message):
    """Names and numbers in the note that the user never said."""
    words = re.findall(r"(?<!^)\b[A-Z0-9]\w*", fact)
    return [w for w in words if w.lower() not in message.lower()]


if __name__ == "__main__":
    memory, skipped = {}, 0
    for user, _ in TURNS:
        got = note(user)
        if got.key == "nothing":
            skipped += 1
            continue
        if wrong := invented(got.fact, user):
            print(f"REFUSED {got.key}: {got.fact} Nobody said {', '.join(wrong)}.")
            continue
        change = " (replaces the old one)" if got.key in memory else ""
        memory[got.key] = got.fact
        print(f"{got.key}: {got.fact}{change}")
    print(f"\n{len(TURNS)} messages, {len(memory)} facts, {skipped} skipped")
