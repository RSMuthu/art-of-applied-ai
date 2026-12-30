"""Train a GPT on Shakespeare, one letter at a time, and print what it writes.

    uv run python -m tiny_gpt.train --steps 1000
"""

import argparse
import re
import time

import torch
from torch.nn import functional as F

from tiny_gpt.data import DATA, batch, encode, load
from tiny_gpt.model import TinyGPT

ROWS, LENGTH = 64, 128


def pick_device():
    if torch.cuda.is_available():
        return "cuda"
    return "mps" if torch.backends.mps.is_available() else "cpu"


def loss_of(model, x, y):
    return F.cross_entropy(model(x).flatten(0, 1), y.flatten())


@torch.no_grad()
def measure(model, ids, device, batches=20):
    """The same stretches every time, so two measurements can be compared."""
    dice = torch.Generator().manual_seed(1)
    model.eval()
    losses = [loss_of(model, *(t.to(device) for t in batch(ids, ROWS, LENGTH, dice)))
              for _ in range(batches)]
    model.train()
    return torch.stack(losses).mean().item()


def pair_loss(seen, new, letters):
    """The baseline: count which letter follows which, and look nothing else up."""
    counts = torch.ones(letters, letters)
    counts.index_put_((seen[:-1], seen[1:]), torch.tensor(1.0), accumulate=True)
    chance = counts / counts.sum(1, keepdim=True)
    return -chance[new[:-1], new[1:]].log().mean().item()


def words(text):
    return re.findall(r"[a-z]{3,}", text.lower())  # shorter ones appear by luck


def real_words(text, known):
    found = words(text)
    return sum(word in known for word in found) / max(1, len(found))


def longest_copy(sample, text):
    """Does it only repeat the plays? The longest stretch that is in there."""
    best = 0
    for start in range(len(sample)):
        while start + best < len(sample) and sample[start:start + best + 1] in text:
            best += 1
    return best


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--steps", type=int, default=5000)
    ap.add_argument("--device", default=pick_device())
    args = ap.parse_args()

    text = load()
    letters = sorted(set(text))
    ids = encode(text, letters)
    cut = int(0.9 * len(ids))
    seen, new = ids[:cut], ids[cut:]  # the last tenth of the file is never trained on
    known = set(words(text))

    torch.manual_seed(0)
    dice = torch.Generator().manual_seed(0)
    model = TinyGPT(len(letters), LENGTH).to(args.device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=1e-3)
    size = sum(p.numel() for p in model.parameters())
    print(f"{size:,} weights on {args.device}, {len(seen):,} letters to learn from")
    print(f"counting letter pairs scores {pair_loss(seen, new, len(letters)):.2f}\n")

    best, start = float("inf"), time.perf_counter()
    for step in range(args.steps + 1):
        if step % 250 == 0 or step == args.steps:
            old, fresh = (measure(model, part, args.device) for part in (seen, new))
            print(f"step {step:5}  loss {old:.2f}  on new text {fresh:.2f}  "
                  f"{time.perf_counter() - start:4.0f} s", flush=True)
            if fresh < best:
                best = fresh
                torch.save({"letters": letters, "weights": model.state_dict()},
                           DATA / "tiny_gpt.pt")
        if step in (0, 250, 1000, args.steps):
            ids = model.write(encode("\n", letters)[None].to(args.device), 300)
            sample = "".join(letters[i] for i in ids[0].tolist())
            print(f"\n--- it writes: {real_words(sample, known):.0%} real words, "
                  f"at most {longest_copy(sample, text)} letters in a row copied"
                  f"{sample}\n---\n", flush=True)
        x, y = (t.to(args.device) for t in batch(seen, ROWS, LENGTH, dice))
        loss = loss_of(model, x, y)
        optimizer.zero_grad()
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 1.0)
        optimizer.step()
    print(f"best on new text: {best:.2f}, saved to data/tiny_gpt.pt")


if __name__ == "__main__":
    main()
