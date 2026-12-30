"""The steps of one ticket. Each is a function that you can test alone."""

import os
import re

from pydantic import BaseModel
from safety_layer.core import litellm, yes
from triage.core import last_json

MODEL = os.getenv("COURSE_MODEL", "ollama_chat/llama3.1:8b")
PLACES = ("help", "account", "charges", "problems")
WRITE = """You write answers for the support team of Tallybook, an invoicing app.
Use only the facts. If they don't answer it, say that a colleague will look into it.
Never promise money or a date. At most four short sentences, friendly and plain.
Reply with JSON only: {"answer": "...", "source": "..."}
In source, copy the name of the help page that you've used, for example refunds#When.
If you've used no page, leave it empty."""


class Draft(BaseModel):
    answer: str
    source: str = ""


def call(talk, most, timeout=120):
    local = {"num_ctx": 8192} if MODEL.startswith("ollama") else {}
    reply = litellm.completion(model=MODEL, messages=talk, temperature=0,
                               max_tokens=most, timeout=timeout, **local)
    return reply.choices[0].message.content or ""


def awake():
    """Is the model there at all? Costs one token."""
    try:
        call([{"role": "user", "content": "Hi"}], 1, timeout=30)
    except Exception:
        return False
    return True


def ask(system, text, kind, most=300):
    """One question, and a reply that fits the form. One more try if it doesn't."""
    talk = [{"role": "system", "content": system}, {"role": "user", "content": text}]
    for _ in range(2):
        said = call(talk, most)
        try:
            return kind.model_validate_json(last_json(said), strict=False)
        except ValueError as error:
            talk += [{"role": "assistant", "content": said},
                     {"role": "user", "content": f"That didn't fit: {error}. "
                                                 "Reply with the JSON only."}]
    raise ValueError(f"no usable reply after two tries: {said[:80]!r}")


async def look_up(ticket, client):
    """All four places, every time. Decision 4 says why the model doesn't choose."""
    facts = {}
    for place in PLACES:
        words = {"words": ticket[:200]} if place == "help" else {}
        result = await client.call_tool(place, words)
        text = "\n".join(c.text for c in result.content if c.type == "text")
        if result.is_error:  # an error message is no fact, so nobody writes with it
            raise RuntimeError(f"{place}: {text}")
        facts[place] = text
    return facts


def write(ticket, facts):
    seen = "\n\n".join(f"{name}:\n{text}" for name, text in facts.items())
    draft = ask(WRITE, f"Facts:\n{seen or 'none'}\n\nTicket: {ticket}", Draft)
    # the model writes "[logo#Size]" or "page logo#Size". We only keep a name we know
    pages = re.findall(r"\[([\w-]+#[^\]]+)\]", " ".join(facts.values()))
    draft.source = next((page for page in pages if page in draft.source), "")
    return draft


def numbers(text):
    """A date is one number. Otherwise 2026-12-05 would allow "in 12 days"."""
    return set(re.findall(r"\d+(?:[-.,:]\d+)*", text))


def concerns(ticket, facts, draft):
    """Why a person should look at this answer first. An empty list means: fine."""
    seen, found = " ".join(facts.values()), []
    if not draft.source:
        found.append("no page")
    if made_up := numbers(draft.answer) - numbers(f"{seen} {ticket}"):
        found.append(f"made up: {', '.join(sorted(made_up))}")
    if re.search(r"https?:|www\.|\S@\S|\b[A-Z]{2}\d\d[A-Z0-9 ]{8,}", draft.answer):
        found.append("a link, an address or an account number")
    if yes(f'"{draft.answer}"\n\nDoes this text promise that somebody gets money, '
           "or that something is done by a certain day?"):
        found.append("a promise")
    return found
