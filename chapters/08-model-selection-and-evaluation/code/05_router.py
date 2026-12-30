"""Send each request to a small model first, or to the large one, by its kind."""

import json
import os
from pathlib import Path

os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
import litellm  # noqa: E402
import numpy as np  # noqa: E402

from cases import CASES  # noqa: E402

EMBED = os.getenv("COURSE_EMBED", "ollama/nomic-embed-text")
SMALL, LARGE = "ollama_chat/llama3.1:8b", "ollama_chat/nemotron-3-nano:30b"
results = json.loads(Path(__file__).with_name("results.json").read_text())


def embed(texts):
    reply = litellm.embedding(model=EMBED, timeout=120,
                              input=[f"classification: {t}" for t in texts])
    vectors = np.array([d["embedding"] for d in reply.data])
    return vectors / np.linalg.norm(vectors, axis=1, keepdims=True)


def route(vectors, small_ok, i, k=3):
    """The small model gets it if it passed the k most similar other cases."""
    close = vectors @ vectors[i]
    close[i] = -1  # never look at the answer for this case itself
    return SMALL if all(small_ok[j] for j in np.argsort(-close)[:k]) else LARGE


if __name__ == "__main__":
    vectors = embed([c["prompt"] for c in CASES])
    small_ok = [r["ok"] for r in results[SMALL]]
    routed = [route(vectors, small_ok, i) for i in range(len(CASES))]
    print("who answers          right   seconds in all   calls to the large model")
    for name, plan in (("small only", [SMALL] * len(CASES)),
                       ("large only", [LARGE] * len(CASES)), ("router", routed)):
        rows = [results[model][i] for i, model in enumerate(plan)]
        print(f"{name:18} {sum(r['ok'] for r in rows):7} "
              f"{sum(r['seconds'] for r in rows):16.0f} {plan.count(LARGE):26}")
