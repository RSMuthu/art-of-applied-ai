"""One tool call that fills the whole context, and the same tool with a limit."""

import json
import os

os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
from litellm import token_counter  # noqa: E402

MODEL = os.getenv("COURSE_MODEL", "ollama_chat/llama3.1:8b")
TICKETS = [{"number": n, "title": f"Order {n * 7 % 9000} is late", "status": "open",
            "team": "logistics", "created": f"2026-{n % 12 + 1:02}-{n % 28 + 1:02}",
            "text": "I've been waiting for my parcel, and the tracking page has "
                    "shown the same line for a week. When will it arrive?"}
           for n in range(1, 801)]


def search_all(words):
    """What the first version did: every field of every hit."""
    return [t for t in TICKETS if words.lower() in json.dumps(t).lower()]


def search(words, page=1, size=10):
    """Titles only, one page at a time, and a hint what to do next."""
    hits = search_all(words)
    shown = hits[(page - 1) * size:page * size]
    lines = [f"{t['number']}: {t['title']}" for t in shown]
    left = len(hits) - page * size
    if left > 0:
        lines.append(f"{len(hits)} tickets match, {left} more after these. Ask for "
                     f"page={page + 1}, or search with more words.")
    return "\n".join(lines)


def tokens(text):
    return token_counter(MODEL, text=text)


if __name__ == "__main__":
    everything = json.dumps(search_all("parcel"))
    print(f"every field of every hit: {tokens(everything):6,} tokens")
    page = search("parcel")
    print(f"one page of titles:       {tokens(page):6,} tokens\n")
    print(page)
