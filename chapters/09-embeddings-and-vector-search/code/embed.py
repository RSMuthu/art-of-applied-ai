"""Texts to unit vectors, shared by the numbered snippets."""

import os

# Skip LiteLLM's price-list download at import.
os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
import litellm  # noqa: E402
import numpy as np  # noqa: E402

MODEL = os.getenv("COURSE_EMBED", "ollama/nomic-embed-text")


def embed(texts, kind="search_document"):
    """nomic-embed-text wants to know what a text is for: a document or a query."""
    vectors = []
    for start in range(0, len(texts), 64):  # a batch at a time
        batch = texts[start:start + 64]
        if kind:
            batch = [f"{kind}: {text}" for text in batch]
        reply = litellm.embedding(model=MODEL, input=batch, timeout=300)
        vectors += [row["embedding"] for row in reply.data]
    vectors = np.array(vectors, dtype=np.float32)
    return vectors / np.linalg.norm(vectors, axis=1, keepdims=True)
