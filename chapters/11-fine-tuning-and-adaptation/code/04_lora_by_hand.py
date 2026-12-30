"""LoRA by hand: freeze the large matrix, and learn two thin ones next to it."""

import random

import mlx.core as mx
import mlx.nn as nn
import mlx.optimizers as optim
from mlx.utils import tree_flatten
from mlx_lm import load
from small import DATA, EXAM, SMALL, ask_all, only, rows, score

RANK, SCALE, STEPS = 8, 2.0, 600


class Thin(nn.Module):
    def __init__(self, frozen):
        super().__init__()
        self.frozen = frozen  # the old layer, which never changes
        wide_out, packed = frozen.weight.shape
        wide_in = packed * 32 // frozen.bits
        self.a = mx.random.normal((wide_in, RANK)) / wide_in ** 0.5
        self.b = mx.zeros((RANK, wide_out))  # zeros, so at first nothing is different

    def __call__(self, x):
        return self.frozen(x) + SCALE * (x @ self.a) @ self.b


def loss(model, ids, start):
    """How surprised is the model by the right answer? The question doesn't count."""
    guess = model(ids[None, :-1])[0, start - 1:]
    return nn.losses.cross_entropy(guess, ids[start:], reduction="mean")


def lesson(tokenizer, messages):
    question = tokenizer.apply_chat_template(messages[:-1], add_generation_prompt=True)
    whole = tokenizer.apply_chat_template(messages)
    return mx.array(whole), len(question)


if __name__ == "__main__":
    mx.random.seed(11)
    model, tokenizer = load(SMALL)
    frozen = sum(p.size * 8 for _, p in tree_flatten(model.parameters())
                 if p.dtype == mx.uint32)  # eight weights of 4 bits in each number
    model.freeze()
    for layer in model.model.layers:
        for name in ("q_proj", "v_proj"):
            layer.self_attn[name] = Thin(layer.self_attn[name])
            layer.self_attn[name].unfreeze(keys=["a", "b"], recurse=False)
    new = sum(p.size for _, p in tree_flatten(model.trainable_parameters()))
    print(f"{new:,} new numbers, next to {frozen:,} frozen ones\n")

    exercises = [lesson(tokenizer, r["messages"]) for r in rows(DATA / "train.jsonl")]
    dice, optimizer = random.Random(11), optim.Adam(learning_rate=1e-4)
    step, seen = nn.value_and_grad(model, loss), 0.0
    questions = [only(t["text"]) for t in EXAM]
    for n in range(STEPS + 1):
        if n % 200 == 0:
            right = score(ask_all(model, tokenizer, questions)[0])
            print(f"after {n:3} exercises: {right:2} of {len(EXAM)} right"
                  + (f", surprise {seen / 200:.2f}" if n else ""), flush=True)
            seen = 0.0
        value, gradient = step(model, *dice.choice(exercises))
        optimizer.update(model, gradient)
        mx.eval(model.parameters(), optimizer.state)
        seen += value.item()
