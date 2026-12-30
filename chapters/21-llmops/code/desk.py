"""The help desk of this chapter: label a ticket, find a help page, write a reply."""

import json
import os
import sys
from functools import cache
from pathlib import Path

import numpy as np

CHAPTER_5 = Path(__file__).resolve().parents[2] / "05-prompt-engineering"
sys.path.insert(0, str(CHAPTER_5 / "project"))
from triage import core as triage  # noqa: E402  (chapter 5's service, as it is)

litellm = triage.litellm
litellm.suppress_debug_info = True  # its hints would hide our own output
MODEL = os.getenv("COURSE_MODEL", "ollama_chat/llama3.1:8b")
EMBED = os.getenv("COURSE_EMBED", "ollama/nomic-embed-text")
TICKETS = [json.loads(line) for line in
           (CHAPTER_5 / "data" / "tickets.jsonl").read_text().splitlines() if line]
PAGES = {
    "Refunds": "Charged twice, or by mistake? We send the money back to your card "
               "within 5 working days. Refunds are possible for 60 days.",
    "Cancel your plan": "Open Settings, Plan, Cancel. You can use Tallybook until the "
                        "end of the month that you've paid for.",
    "Delete your account": "Only the owner can do this. All invoices are deleted after "
                           "30 days. Export them first.",
    "Lost your phone": "Log in with one of the ten recovery codes that you got when "
                       "you switched on 2FA. No codes? The owner can reset it for you.",
    "Roles": "An owner pays and can delete. An admin can do everything else. A viewer "
             "can only read.",
    "Your logo": "Open Settings, Design. PNG or JPEG, at most 2 MB.",
    "Late payments": "A reminder goes out 7 days after the due date. You can change "
                     "the text and the number of days under Settings, Reminders.",
    "Export": "Open Reports, Export. You get a CSV file for your accountant.",
}


@cache
def vectors(texts, kind):
    found = litellm.embedding(model=EMBED, input=[f"{kind}: {t}" for t in texts])
    v = np.array([row["embedding"] for row in found.data])
    return v / np.linalg.norm(v, axis=1, keepdims=True)


def label(ticket):
    return triage.classify(ticket)


def search(ticket):
    """The title of the best page, and how similar it is."""
    pages = vectors(tuple(f"{t}. {text}" for t, text in PAGES.items()),
                    "search_document")
    scores = pages @ vectors((ticket,), "search_query")[0]
    return list(PAGES)[scores.argmax()], float(scores.max())


def question(ticket, page):
    return [{"role": "system", "content":
             "You answer customers of Tallybook, an invoicing app. Use only the help "
             "page. Two sentences."},
            {"role": "user", "content":
             f"Help page: {page}\n{PAGES[page]}\n\nTicket: {ticket}"}]


def write(messages, model=MODEL):
    return litellm.completion(model=model, messages=messages, temperature=0,
                              max_tokens=120, timeout=120)
