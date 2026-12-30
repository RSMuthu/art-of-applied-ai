"""Self-attention from scratch, on four words whose vectors you can read."""

import time

import numpy as np
import torch

WORDS = ["client", "lost", "invoice", "it"]
#              person thing action pointer    (made up by hand, so we can follow it)
X = np.array([[1, 0, 0, 0],
              [0, 0, 1, 0],
              [0, 1, 0, 0],
              [0, 0, 0, 1]], dtype=float)
ASK = np.array([[1, 0, 0, 0],  # a person asks for persons
                [0, 1, 0, 0],  # a thing asks for things
                [1, 1, 0, 0],  # an action asks who did it, and to what
                [0, 1, 0, 0]], dtype=float) * 4  # a pointer asks for a thing
ANSWER = np.eye(4)  # each word announces what it is
CARRY = np.eye(4)  # and hands over all of its meaning


def softmax(scores):
    e = np.exp(scores - scores.max(axis=-1, keepdims=True))
    return e / e.sum(axis=-1, keepdims=True)


def attention(x, ask, answer, carry, no_peeking=False):
    q, k, v = x @ ask, x @ answer, x @ carry
    scores = q @ k.T / np.sqrt(k.shape[-1])
    if no_peeking:  # a word may look at itself and to the left
        scores[np.triu_indices(len(x), 1)] = -np.inf
    listen = softmax(scores)
    return listen @ v, listen


def show(listen):
    print("         " + "".join(f"{w:>9}" for w in WORDS))
    for word, row in zip(WORDS, listen):
        print(f"{word:9}" + "".join(f"{p:9.0%}" for p in row))


new, listen = attention(X, ASK, ANSWER, CARRY)
print("how much each row listens to each column")
show(listen)
print("\n'it' before:", X[3], " after:", new[3].round(2))
print("\nthe same, when a word can't look ahead")
masked, listen = attention(X, ASK, ANSWER, CARRY, no_peeking=True)
show(listen)

theirs = torch.nn.functional.scaled_dot_product_attention(
    *(torch.tensor(X @ m) for m in (ASK, ANSWER, CARRY)), is_causal=True)
print("\nsame numbers as PyTorch:", np.allclose(masked, theirs))

print("\nwords    scores to work out    time")
for n in (500, 1000, 2000, 4000):
    x, m = np.random.default_rng(0).normal(size=(n, 64)), np.eye(64)
    attention(x, m, m, m)
    start = time.perf_counter()
    for _ in range(5):
        attention(x, m, m, m)
    print(f"{n:5}  {n * n:15,}  {(time.perf_counter() - start) * 200:12.0f} ms")
