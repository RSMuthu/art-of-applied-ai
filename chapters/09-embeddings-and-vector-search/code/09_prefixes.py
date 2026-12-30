"""Does the search find the answer, or a question that looks like the query?"""

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from embed import embed  # noqa: E402

PAIRS = [  # what a user asks, the answer, and an entry that only looks alike
    ("How do I get my money back?", "Refunds go to the original card in 14 days.",
     "How do I get my invoice?"),
    ("Can I pay by bank transfer?", "We accept cards and SEPA transfers.",
     "Can I pay in two parts?"),
    ("Why was I charged twice?", "A second charge is usually a card reservation "
     "that disappears after three days.", "Why was I charged VAT?"),
    ("How do I change my email address?", "Contact details are under Settings, Profile.",
     "How do I change my password?"),
    ("Who can see my invoices?", "Only members of your team with the finance role have "
     "access to billing documents.", "Who can see my profile?"),
    ("Where is my data stored?", "All customer records are kept in Frankfurt, Germany.",
     "Where is my export?"),
    ("How do I cancel?", "Subscriptions end at the end of the month when you press "
     "Stop in the plan settings.", "How do I upgrade?"),
    ("Do you have an app for phones?", "Tallybook runs on iOS and Android.",
     "Do you have a desktop version?"),
]


if __name__ == "__main__":
    questions = [q for q, *_ in PAIRS]
    entries = [text for _, *both in PAIRS for text in both]
    print("prefixes                      answer first   answer above its lookalike")
    for name, for_query, for_entry in (
            ("none", None, None),
            ("document for both", "search_document", "search_document"),
            ("query and document", "search_query", "search_document")):
        scores = embed(questions, for_query) @ embed(entries, for_entry).T
        first = sum(row.argmax() == 2 * i for i, row in enumerate(scores))
        above = sum(row[2 * i] > row[2 * i + 1] for i, row in enumerate(scores))
        print(f"{name:28} {first:6} of 8 {above:20} of 8")
