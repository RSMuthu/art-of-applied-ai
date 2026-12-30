"""Production problem 2: training loss falls, and loss on new data goes back up."""

import copy

import torch
from torch import nn

torch.set_num_threads(1)  # faster for models this small

def payments(n, seed):
    """Unusual payments sit outside a circle. One label in ten is wrong."""
    dice = torch.Generator().manual_seed(seed)
    x = torch.rand(n, 2, generator=dice) * 2 - 1
    wrong = torch.rand(n, generator=dice) < 0.1
    return x, ((x.norm(dim=1) > 0.75) ^ wrong).float()


def train(rows=100, dropout=0.0, steps=1500):
    torch.manual_seed(0)
    x, y = payments(rows, seed=1)
    new_x, new_y = payments(2000, seed=2)
    model = nn.Sequential(nn.Linear(2, 256), nn.ReLU(), nn.Dropout(dropout),
                          nn.Linear(256, 256), nn.ReLU(), nn.Dropout(dropout),
                          nn.Linear(256, 1))
    optimizer = torch.optim.Adam(model.parameters(), lr=1e-3)
    score = nn.functional.binary_cross_entropy_with_logits
    log, best = [], (float("inf"), 0, None)
    for step in range(steps + 1):
        loss = score(model(x).squeeze(1), y)
        if step % 50 == 0:
            model.eval()  # dropout off while we measure
            with torch.no_grad():
                new = score(model(new_x).squeeze(1), new_y).item()
            model.train()
            log.append((step, loss.item(), new))
            if new < best[0]:
                best = new, step, copy.deepcopy(model.state_dict())
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
    return log, best


if __name__ == "__main__":
    log, best = train()
    print("100 rows     loss on them    loss on 2,000 new rows")
    for step, seen, new in log:
        if step in (0, 50, 100, 200, 500, 1000, 1500):
            print(f"step {step:4}    {seen:11.3f}    {new:21.3f}")
    print(f"\nkeep the best checkpoint: step {best[1]}, loss {best[0]:.3f}")
    for name, rows, dropout in (("dropout 0.5", 100, 0.5), ("2,000 rows", 2000, 0.0)):
        log, best = train(rows, dropout)
        print(f"{name:12} last step {log[-1][2]:.3f}, best {best[0]:.3f} at {best[1]}")
