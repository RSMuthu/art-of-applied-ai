"""Six sentences as points, and how close they are to each other."""

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from embed import embed  # noqa: E402

TEXTS = ["How do I get my money back?", "Our refund policy",
         "I want to return these shoes.", "The bank of the river is muddy.",
         "The bank charges a monthly fee.", "Wie bekomme ich mein Geld zurück?"]


def cosine(a, b):
    """The angle between two vectors: 1 means the same direction."""
    return a @ b / (np.linalg.norm(a) * np.linalg.norm(b))


if __name__ == "__main__":
    print("by hand:", round(cosine(np.array([3, 4]), np.array([4, 3])), 2),
          "and", round(cosine(np.array([3, 4]), np.array([-4, 3])), 2))
    vectors = embed(TEXTS, kind="clustering")
    print(len(vectors[0]), "numbers for each sentence, the first five:",
          vectors[0][:5].round(3))
    for i, text in enumerate(TEXTS):
        row = " ".join(f"{cosine(vectors[i], v):5.2f}" for v in vectors)
        print(f"{text:35} {row}")
