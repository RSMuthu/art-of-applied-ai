"""Ask a model about a company it has never heard of. Then give it the page."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from handbook import ask, load  # noqa: E402
from questions import QUESTIONS  # noqa: E402

if __name__ == "__main__":
    pages = {c["id"]: c["text"] for c in load()}
    asked = [q for q in QUESTIONS if q[0] == "place"]
    closed = opened = 0
    for _, question, right, fact in asked:
        alone = ask("You're the assistant of the company Kestrel Bikes. Answer an "
                    f"employee in one sentence.\n\n{question}", words=60)
        reading = ask(f"{pages[right]}\n\nAnswer in one sentence, using only the text "
                      f"above.\n\n{question}", words=60)
        closed, opened = closed + (fact in alone), opened + (fact in reading)
        if "notice" in question:
            print(f"{question}\n  alone:         {alone}\n  with the page: {reading}\n")
    print(f"right without the page: {closed} of {len(asked)}")
    print(f"right with the page:    {opened} of {len(asked)}")
