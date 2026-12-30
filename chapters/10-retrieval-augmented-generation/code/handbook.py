"""The handbook of Kestrel Bikes, a company that doesn't exist, cut at its headings."""

import os
import random
import re
from pathlib import Path

os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
import litellm  # noqa: E402
import numpy as np  # noqa: E402

MODEL = os.getenv("COURSE_MODEL", "ollama_chat/llama3.1:8b")
EMBED = os.getenv("COURSE_EMBED", "ollama/nomic-embed-text")
FOLDER = Path(__file__).parents[1] / "project" / "handbook"


def load(today="2026-06-01", groups=("all",)):
    """The chunks that are valid today, and that these groups may read."""
    chunks = []
    for path in sorted(FOLDER.glob("*.md")):
        head, body = path.read_text().split("---\n", 2)[1:]
        meta = dict(line.split(": ", 1) for line in head.strip().splitlines())
        meta |= {"file": path.stem}
        if today and not meta["valid_from"] <= today <= meta["valid_to"]:
            continue  # "open" sorts after every date
        if groups and meta["access"] not in groups:
            continue
        for part in re.split(r"^## ", body, flags=re.M)[1:]:
            name, text = part.split("\n", 1)
            chunks.append(meta | {"id": f"{path.stem}#{name}",
                                  "text": f"{meta['title']} > {name}\n{text.strip()}"})
    return chunks


def parts(count=300):
    """The catalogue of the workshop: many short entries that look the same."""
    dice = random.Random(7)
    kinds = ["Brake pad", "Inner tube", "Chain", "Saddle", "Pedal", "Front light",
             "Bell", "Spoke set", "Rear tyre", "Handlebar grip"]
    return [{"id": f"KB-{n}", "text": f"Spare part KB-{n}\n{dice.choice(kinds)}, "
             f"{dice.randrange(5, 90)}.50 euros, shelf {dice.choice('ABCDEFG')}"
             f"{dice.randrange(1, 40)}"} for n in dice.sample(range(4000, 5000), count)]


def embed(texts, kind):
    """`kind` is "query" for a question and "document" for a chunk."""
    reply = litellm.embedding(model=EMBED, timeout=300,
                              input=[f"search_{kind}: {t}" for t in texts])
    vectors = np.array([d["embedding"] for d in reply.data])
    return vectors / np.linalg.norm(vectors, axis=1, keepdims=True)


def ask(prompt, words=200, **more):
    reply = litellm.completion(
        model=MODEL, temperature=0, max_tokens=words, timeout=300, num_ctx=8192,
        messages=[{"role": "user", "content": prompt}], **more)
    return reply.choices[0].message.content.strip()


if __name__ == "__main__":
    chunks = load()
    print(len(chunks), "chunks from", len({c["file"] for c in chunks}), "documents")
