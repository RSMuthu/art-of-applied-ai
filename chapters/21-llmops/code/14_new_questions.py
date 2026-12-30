"""Something new happens to your customers. Which of three checks sees it?"""

import re
from collections import Counter

import desk
import numpy as np

NEW = [  # Tallybook Pay came on Monday: clients can pay an invoice by card
    "Which cards can my clients use with Tallybook Pay?",
    "A client paid by card on Tuesday. When does the money reach my bank?",
    "Tallybook Pay wants to verify my business. Which papers do you need?",
    "One client disputes a card payment of 300 dollars. What do I have to do now?",
    "Can I switch on card payments for some clients only?",
    "The pay button is missing on the invoices that I send to France.",
    "How much do you keep from each card payment?",
    "My client paid the same invoice twice by card. How do I send one payment back?",
]
WEEKS = {"two weeks ago": 0, "last week": 0, "this week": 8}


def far_away(texts, known):
    """How many are less similar to all known tickets than those are to each other?"""
    a, b = (desk.vectors(tuple(t), "clustering") for t in (texts, known))
    own = b @ b.T
    np.fill_diagonal(own, 0)  # a ticket doesn't count as its own neighbour
    line = np.quantile(own.max(axis=1), 0.05)
    return int(((a @ b.T).max(axis=1) < line).sum())


def words(texts):
    """In how many tickets does each word appear?"""
    return Counter(w for t in texts for w in set(re.findall(r"[a-z]{3,}", t.lower())))


def new_words(texts, known):
    """Often this week, and at most once before."""
    old = words(known)
    return [f"{w} ({n})" for w, n in words(texts).most_common() if n > 2 > old[w]]


if __name__ == "__main__":
    tickets = [t["text"] for t in desk.TICKETS]
    known, live = tickets[:24], tickets[24:]
    for n, (week, count) in enumerate(WEEKS.items()):
        texts = live[n * 5:n * 5 + 6] + NEW[:count]
        labels = [desk.label(t) for t in texts]
        print(f"{week}, {len(texts)} tickets")
        print("  labels:        ", ", ".join(f"{n} {c}" for c, n in Counter(
            found.category for found in labels).most_common()))
        print(f"  far from all:   {far_away(texts, known)}")
        print(f"  new words:      {', '.join(new_words(texts, known)) or '-'}\n")
    print("the labels of the new ones")
    for text, found in zip(NEW, labels[-len(NEW):]):
        print(f"  {found.category + ', ' + found.urgency:16} {text}")
