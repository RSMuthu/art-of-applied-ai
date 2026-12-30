"""One ticket in, two labels out, whatever happens to the model."""

import os
import re
import time

import litellm
from triage import core

from triage_ops import release
from triage_ops.tracing import tracer

litellm.suppress_debug_info = True  # its hints don't belong in a log
TOKENS_A_DAY = int(os.getenv("TOKENS_A_DAY", "200000"))  # for one customer
RULES = [  # the first one that fits decides
    ("billing", r"charg|refund|bill|price|plan|receipt|tax|\$"),
    ("account", r"log ?in|password|2fa|access|owner|delete|email address|user"),
    ("feature_request", r"would love|please add|could you add|support for|wish"),
    ("how_to", r"how (do|can|to)|where|is there a way|can i"),
]


def rules(text):
    text = text.lower()
    category = next((c for c, words in RULES if re.search(words, text)), "bug")
    urgent = re.search(r"nobody|can't|cannot|locked|asap|today|down|urgent", text)
    return category, "high" if urgent else "normal"


def label(text, customer, store):
    now, start = release.load(), time.perf_counter()
    version = release.version_for(customer, now)
    used = sum(store.tokens(time.time() - 86_400).get(customer, (0, 0)))
    answer = {"version": version, "who": "model", "tokens_in": 0, "tokens_out": 0}
    with tracer.start_as_current_span("ticket") as span:
        mode = "rules" if used > TOKENS_A_DAY else now["mode"]
        if mode == "model":
            try:
                got = core.classify(text, version)
                answer |= {"category": got.category, "urgency": got.urgency,
                           "tokens_in": got.prompt_tokens,
                           "tokens_out": got.completion_tokens}
            except Exception as e:  # down, slow, or nonsense twice in a row
                span.record_exception(e)
                mode = "rules"
        if mode == "rules":
            answer["category"], answer["urgency"] = rules(text)
            answer["who"] = "rules"
        elif mode == "off":
            answer |= {"category": "unsorted", "urgency": "normal", "who": "person"}
        answer["ms"] = round((time.perf_counter() - start) * 1000)
        name = store.add(customer, text, answer)
        span.set_attributes({"app.ticket": name, "app.customer": customer,
                             "app.version": version, "app.who": answer["who"]})
    return {"id": name, **answer}
