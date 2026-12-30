"""Round a model's weights to a few bits, and see what it can still do."""

import copy

import torch
from torch import nn

torch.set_num_threads(2)
BLOCK = 32  # weights that share one scale, as in Ollama's 4-bit files


def quantize(weights, bits):
    """Each block of 32 gets a scale. Then every weight becomes a small whole number."""
    top = 2 ** (bits - 1) - 1  # 7 for 4 bits: whole numbers from -7 to 7
    blocks = weights.reshape(-1, BLOCK)
    scale = blocks.abs().amax(dim=1, keepdim=True).clamp(min=1e-8) / top
    return ((blocks / scale).round() * scale).reshape(weights.shape)


def sums(n, dice):
    """Two numbers up to 999, digit by digit, and the four digits of their sum."""
    a, b = torch.randint(0, 1000, (2, n), generator=dice)
    digits = torch.stack([x // 10**i % 10 for x in (a, b) for i in (2, 1, 0)], dim=1)
    total = torch.stack([(a + b) // 10**i % 10 for i in (3, 2, 1, 0)], dim=1)
    return nn.functional.one_hot(digits, 10).float().flatten(1), total


def train(steps=3000):
    torch.manual_seed(0)
    dice = torch.Generator().manual_seed(0)
    model = nn.Sequential(nn.Linear(60, 256), nn.ReLU(), nn.Linear(256, 256), nn.ReLU(),
                          nn.Linear(256, 40))
    optimizer = torch.optim.Adam(model.parameters(), lr=2e-3)
    slower = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, steps)
    for _ in range(steps):
        x, y = sums(512, dice)
        loss = nn.functional.cross_entropy(model(x).view(-1, 10), y.flatten())
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
        slower.step()
    return model


def right(model):
    x, y = sums(5000, torch.Generator().manual_seed(1))
    correct = model(x).view(-1, 4, 10).argmax(-1) == y
    return correct.float().mean().item(), correct.all(dim=1).float().mean().item()


if __name__ == "__main__":
    model = train()
    size = sum(p.numel() for p in model.parameters())
    print(f"{size:,} weights learned to add numbers up to 999\n")
    print("bits   size     digits right   whole sums right")
    for bits in (32, 8, 6, 5, 4, 3, 2):
        small = copy.deepcopy(model)
        if bits < 32:
            for layer in small[::2]:
                rows = layer.weight.data
                pad = -rows.numel() % BLOCK
                flat = quantize(nn.functional.pad(rows.flatten(), (0, pad)), bits)
                layer.weight.data = flat[:rows.numel()].view(rows.shape)
        each, whole = right(small)
        kilobytes = size * (bits + (32 / BLOCK if bits < 32 else 0)) / 8 / 1000
        print(f"{bits:4}   {kilobytes:4.0f} KB   {each:12.1%}   {whole:16.1%}")
