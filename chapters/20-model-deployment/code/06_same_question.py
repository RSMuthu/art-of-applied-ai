"""Two questions look alike. May the second one get the answer to the first?"""

import os

import numpy as np

os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
import litellm  # noqa: E402

EMBED = os.getenv("COURSE_EMBED", "ollama/nomic-embed-text")
SAME = [("How do I cancel my order?", "How can I cancel an order?"),
        ("When will my bike arrive?", "What's the delivery date of my bike?"),
        ("Can I pay by invoice?", "Is it possible to pay with an invoice?"),
        ("Where can I park the company bike?", "Where do I leave the company bike?"),
        ("How long is the warranty?", "How many years of warranty do I get?"),
        ("I forgot my password.", "I can't remember my password, what now?"),
        ("Do you ship to Norway?", "Can you send a bike to Norway?"),
        ("How do I return a helmet?", "I want to send a helmet back. How?")]
OTHER = [("How do I cancel my order?", "How do I change my order?"),
         ("Can I ride it in the rain?", "Can't I ride it in the rain?"),
         ("Can I pay by invoice?", "Can I pay my last invoice?"),
         ("Do you ship to Norway?", "Do you ship from Norway?"),
         ("How long is the warranty on the frame?",
          "How long is the warranty on the battery?"),
         ("Is the lock included?", "Is the lock not included?"),
         ("What does the small check cost?", "What does the large check cost?"),
         ("How many vacation days do I have in 2025?",
          "How many vacation days do I have in 2026?")]


def close(pairs):
    """Cosine similarity for each pair. 1.00 means that they point the same way."""
    texts = [f"search_query: {text}" for pair in pairs for text in pair]
    data = litellm.embedding(model=EMBED, input=texts).data
    v = np.array([d["embedding"] for d in data])
    v /= np.linalg.norm(v, axis=1, keepdims=True)
    return (v[::2] * v[1::2]).sum(axis=1)


if __name__ == "__main__":
    same, other = close(SAME), close(OTHER)
    print("another question, and still very close:")
    for i in np.argsort(-other)[:4]:
        print(f"  {other[i]:.2f}  {OTHER[i][0]}  /  {OTHER[i][1]}")
    print("the same question, and further away:")
    for i in np.argsort(same)[:3]:
        print(f"  {same[i]:.2f}  {SAME[i][0]}  /  {SAME[i][1]}")
    print("\nlimit   answered from the cache   and it was the wrong answer")
    for limit in (0.80, 0.85, 0.90, 0.95, 0.98):
        print(f"{limit:5.2f} {(same >= limit).sum():13} of {len(SAME)} "
              f"{(other >= limit).sum():25} of {len(OTHER)}")
