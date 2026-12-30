"""Production problem 3: same code, same data, a different result every run."""

import statistics

import torch
from torch import nn

torch.set_num_threads(1)  # faster for models this small

def train(seed=None, neurons=4):
    if seed is not None:
        torch.manual_seed(seed)
    data = torch.Generator().manual_seed(1)  # the data never changes
    x = torch.rand(1500, 2, generator=data) * 2 - 1
    y = (x.norm(dim=1) > 0.75).float()
    model = nn.Sequential(nn.Linear(2, neurons), nn.ReLU(), nn.Linear(neurons, 1))
    optimizer = torch.optim.SGD(model.parameters(), lr=0.5)
    for _ in range(800):
        guess = model(x[:500]).squeeze(1)
        loss = nn.functional.binary_cross_entropy_with_logits(guess, y[:500])
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
    return ((model(x[500:]).squeeze(1) > 0) == y[500:].bool()).float().mean().item()


if __name__ == "__main__":
    torch.manual_seed(2024)  # stands in for "whatever the clock said"
    print("no seed:    ", "  ".join(f"{train():.1%}" for _ in range(4)))
    print("seed 0:     ", "  ".join(f"{train(seed=0):.1%}" for _ in range(4)))
    for neurons in (4, 6):
        runs = [train(seed, neurons) for seed in range(20)]
        print(f"{neurons} neurons, 20 seeds: median {statistics.median(runs):.1%}, "
              f"worst {min(runs):.1%}, best {max(runs):.1%}")
