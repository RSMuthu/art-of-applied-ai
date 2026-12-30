"""Tracing in small: every step notes when it ran, how long, and inside what."""

import secrets
import time
from contextlib import contextmanager
from contextvars import ContextVar

import desk

inside = ContextVar("inside", default=None)
SPANS = []  # ponytail: a list, OpenTelemetry sends them away in the next snippet


@contextmanager
def span(name, **facts):
    parent = inside.get()
    me = {"trace": parent["trace"] if parent else secrets.token_hex(4),
          "id": secrets.token_hex(4), "parent": parent and parent["id"],
          "name": name, "start": time.time(), **facts}
    before = inside.set(me)
    try:
        yield me
    except Exception as e:
        me["error"] = type(e).__name__
        raise
    finally:
        me["ms"] = round((time.time() - me["start"]) * 1000)
        inside.reset(before)
        SPANS.append(me)


def handle(ticket, **facts):
    """Three steps for one ticket, each in its own span."""
    with span("ticket", ticket=ticket, **facts) as whole:
        with span("label") as s:
            labels = desk.label(ticket)
            s |= {"model": labels.model, "prompt": labels.prompt_version,
                  "in": labels.prompt_tokens, "out": labels.completion_tokens,
                  "result": f"{labels.category}, {labels.urgency}"}
        with span("search") as s:
            page, score = desk.search(ticket)
            s |= {"result": page, "score": round(score, 2)}
        with span("write", model=desk.MODEL) as s:
            s["messages"] = desk.question(ticket, page)
            reply = desk.write(s["messages"])
            s |= {"in": reply.usage.prompt_tokens, "out": reply.usage.completion_tokens,
                  "result": reply.choices[0].message.content}
        whole["result"] = s["result"]
    return whole


def tree(spans, parent=None, depth=0):
    for s in sorted(spans, key=lambda s: s["start"]):
        if s["parent"] == parent:
            tokens = f"{s['in']:5} in {s['out']:4} out" if "in" in s else ""
            print(f"{'  ' * depth + s['name']:12} {s['ms']:6} ms {tokens:18} "
                  f"{s['result'][:44]}")
            tree(spans, s["id"], depth + 1)
