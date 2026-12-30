"""Four readers answer a question and are gone. Then comes a second question."""

import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from trip import HOUSES, model  # noqa: E402

CHOICE = ("castle", "farmhouse", "lake-house", "old-mill")
FIRST = "What does a weekend cost? Answer in one sentence."
SECOND = ("Biscuit wants to come along, and he's a dog. In which of these four houses "
          "may he stay? Give a short reason for each. If it isn't in the text, say "
          "that you don't know.")
NOTES = ("Write down what matters for choosing a house: beds, price, cleaning, dogs, "
         "free weekends in June, and anything that could stop us. One short line for "
         "each fact.")


def reader(house, *tasks):
    """A fresh context. When it's done, only the answers are left."""
    listing = (HOUSES / f"{house}.md").read_text()
    return [model().invoke(f"{listing}\n\n{task}").text.strip() for task in tasks]


def main_agent(texts):
    return model().invoke("\n\n".join(texts) + f"\n\n{SECOND}").text.strip()


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as folder:
        messages = []
        for house in CHOICE:
            answer, notes = reader(house, FIRST, NOTES)
            messages.append(f"{house}: {answer}")
            Path(folder, f"{house}.md").write_text(f"# {house}\n{notes}")
        print("what the readers said:\n  " + "\n  ".join(m[:86] for m in messages))
        print(f"\nthe main agent, with these messages:\n{main_agent(messages)}")
        notes = [path.read_text() for path in sorted(Path(folder).iterdir())]
        print(f"\nthe main agent, with the notes in the folder:\n{main_agent(notes)}")
