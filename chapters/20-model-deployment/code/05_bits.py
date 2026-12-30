"""One small model with 16, 8, 6, 4, 3 and 2 bits. What can it still do?

It needs a Mac with Apple's MLX. On Linux, `mlx[cuda]` or `mlx[cpu]` do the same.
"""

import json
import os
from math import exp
from pathlib import Path

import mlx.core as mx
import mlx.nn as nn
from mlx.utils import tree_flatten
from mlx_lm import generate, load

MODEL = os.getenv("COURSE_MODEL_16BIT", "Qwen/Qwen2.5-1.5B-Instruct")  # 3.1 GB
CHAPTERS = Path(__file__).resolve().parents[2]
TICKETS = [json.loads(line) for line in next(
    CHAPTERS.glob("05-*/data/tickets.jsonl")).read_text().splitlines()]
PAGES = "\n\n".join(path.read_text().split("---")[2] for path in sorted(
    next(CHAPTERS.glob("10-*/project/handbook")).glob("t*.md")))
LABELS = {"billing": "money, charges, refunds, taxes", "bug": "something is broken",
          "account": "login, users, access, closing an account",
          "how_to": "a question how to do something", "feature_request": "a wish"}
RULES = "Which label fits this support ticket?\n" + "\n".join(
    f"{name}: {what}" for name, what in LABELS.items())


def chat(tok, text):
    return tok.apply_chat_template([{"role": "user", "content": text}],
                                   add_generation_prompt=True)


def label(model, tok, ticket):
    """We don't let it write. We look which label is the most likely next word."""
    ids = chat(tok, f"{RULES}\n\nTicket: {ticket}\n\nReply with the label only.")
    scores = model(mx.array([ids]))[0, -1]
    return max(LABELS, key=lambda name: scores[tok.encode(name)[0]].item())


def surprise(model, tok, text):
    """Between how many words does it hesitate, on average, when it reads the text?"""
    ids = mx.array([tok.encode(text)])
    loss = nn.losses.cross_entropy(model(ids[:, :-1]).astype(mx.float32), ids[:, 1:])
    return exp(loss.mean().item())


if __name__ == "__main__":
    print("bits     size   tickets   hesitates between   "
          "What is the capital of France?")
    for bits in (16, 8, 6, 4, 3, 2):
        model, tok = load(MODEL)
        if bits < 16:
            nn.quantize(model, group_size=64, bits=bits)
        mx.eval(model.parameters())
        size = sum(part.nbytes for _, part in tree_flatten(model.parameters())) / 1e9
        good = sum(label(model, tok, t["text"]) == t["category"] for t in TICKETS)
        paris = chat(tok, "What is the capital of France? Answer in one sentence.")
        says = generate(model, tok, paris, max_tokens=12)
        print(f"{bits:4} {size:5.2f} GB   {good:2} of {len(TICKETS)} "
              f"{surprise(model, tok, PAGES):11,.0f} words   {says.strip()[:34]}",
              flush=True)
