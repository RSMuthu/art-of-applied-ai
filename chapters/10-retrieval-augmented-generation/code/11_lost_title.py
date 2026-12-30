"""The right page is in the prompt, and the answer is wrong. It lost its title."""

import re
import runpy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from handbook import ask, embed, load  # noqa: E402

find = runpy.run_path(str(Path(__file__).with_name("02_rag.py")))["find"]


def questions(chunks):
    """Eight countries and six offices. Their pages differ in one word or number."""
    for chunk in chunks:
        file, part = chunk["id"].split("#")
        kind, _, name = file.partition("-")
        if kind == "country" and part == "Salary":
            fact = re.search(r"write to (.+)\.", chunk["text"])[1]
            yield (f"Who can I ask about my payslip in {name.title()}?",
                   chunk["id"], fact)
        if kind == "office" and part == "Opening hours":
            fact = re.search(r"to (\d+:\d+)", chunk["text"])[1]
            yield f"When does the {name.title()} office close?", chunk["id"], fact
        if kind == "office" and part == "Parking and visitors":
            fact = re.search(r"There are (\d+)", chunk["text"])[1]
            yield (f"How many parking spaces does the {name.title()} office have?",
                   chunk["id"], fact)


if __name__ == "__main__":
    chunks = load()
    asked = list(questions(chunks))
    bare = [c | {"text": c["text"].split("\n", 1)[1]} for c in chunks]
    print("the chunk has ...    page in the prompt   right answer")
    for name, version in (("only its text", bare), ("its title, too", chunks)):
        vectors = embed([c["text"] for c in version], "document")
        there = good = 0
        for question, right, fact in asked:
            pages = find(question, version, vectors, k=10)
            text = ask("\n\n".join(p["text"] for p in pages) + "\n\nAnswer in one "
                       f"sentence, using only the pages above: {question}")
            there += right in [p["id"] for p in pages]
            good += fact in text
        print(f"{name:20} {there:9} of {len(asked)} {good:10} of {len(asked)}",
              flush=True)
