"""The index has the rules of two years. Which ones does the assistant quote?"""

import runpy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from handbook import embed, load  # noqa: E402

rag = runpy.run_path(str(Path(__file__).with_name("02_rag.py")))
QUESTIONS = [  # what's right in 2026, and what was right before
    ("How many vacation days do I get?", "28", "26"),
    ("How many vacation days can I take into the next year?", "5", "10"),
    ("Until when do I have to use the days that are left over?", "31 March", "30 June"),
    ("How many days a week can I work from home?", "3", "2"),
    ("For how many days a year can I work from another EU country?", "30", "10"),
    ("How much money do I get for a chair at home?", "300", "150"),
    ("How many weeks before my vacation do I have to ask?", "two", "four"),
]


def has(fact, text):
    return f" {fact} " in f" {text.replace(',', ' ').replace('.', ' ')} "


if __name__ == "__main__":
    print("in the index            right   old rule   both")
    for name, today in (("all versions", None), ("valid on 1 June 2026", "2026-06-01")):
        chunks = load(today=today)
        vectors = embed([c["text"] for c in chunks], "document")
        counts = {"right": 0, "old": 0, "both": 0}
        for question, new, old in QUESTIONS:
            text = rag["answer"](question, rag["find"](question, chunks, vectors))
            seen = has(new, text), has(old, text)
            key = {(True, False): "right", (False, True): "old", (True, True): "both"}
            if seen in key:
                counts[key[seen]] += 1
        print(f"{name:21} {counts['right']:7} {counts['old']:10} {counts['both']:6}")
