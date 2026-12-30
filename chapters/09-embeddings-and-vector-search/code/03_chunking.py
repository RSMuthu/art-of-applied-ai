"""Cut the papers of some companies in two ways, and count what got broken."""

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1] / "project"))
from doc_search.core import chunk, documents  # noqa: E402

TEXTS = documents()


def fixed(text, size=600):
    """Every `size` characters, wherever that is."""
    return [text[i:i + size] for i in range(0, len(text), size)]


def damage(chunks):
    """Pieces that start in the middle, and rows of a table without its header."""
    return (sum(bool(re.match(r"[a-z]", c)) for c in chunks),
            sum("|---" not in c and bool(re.search(r"^\|.*\|$", c, re.M))
                for c in chunks))


if __name__ == "__main__":
    print("cut              chunks   start mid-sentence   rows without a header")
    for name, cut in (("600 characters", fixed), ("by structure", chunk)):
        chunks = [c for text in TEXTS for c in cut(text)]
        print(f"{name:15} {len(chunks):7} {damage(chunks)[0]:20} "
              f"{damage(chunks)[1]:23}")
    text = next(text for text in TEXTS if "| Velocargo" in text)
    for name, cut in (("600 characters", fixed), ("by structure", chunk)):
        half = next(c for c in cut(text) if "| Velocargo" in c)
        print(f"\n--- {name}\n{half[:330]}")
