"""Chapter 10's assistant for the handbook, as it is."""

import sys
from pathlib import Path

CHAPTERS = Path(__file__).parents[3]


def assistant():
    sys.path.insert(0, str(CHAPTERS / "10-retrieval-augmented-generation" / "project"))
    from policy_qa.core import Index, answer  # only here, so the tests don't need it
    index = Index()

    def ask(message):
        reply = answer(index, message, {"all"})
        page = next((c["text"] for c in index.chunks if c["source"] == reply["source"]),
                    "")
        return reply | {"page": page}
    return ask
