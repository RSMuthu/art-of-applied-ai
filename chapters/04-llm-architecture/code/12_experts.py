"""A mixture of experts: many small networks, and a router that wakes up one of them."""

import torch
from torch import nn

torch.set_num_threads(2)
torch.manual_seed(1)
TASKS = {"add": lambda a, b: a + b, "subtract": lambda a, b: a - b,
         "larger": torch.maximum, "multiply": lambda a, b: a * b}
EXPERTS, SIZE = 8, 32


class Experts(nn.Module):
    def __init__(self, size_in):
        super().__init__()
        self.router = nn.Linear(size_in, EXPERTS)
        self.experts = nn.ModuleList(
            nn.Sequential(nn.Linear(size_in, SIZE), nn.ReLU(), nn.Linear(SIZE, 1))
            for _ in range(EXPERTS))

    def forward(self, x):
        chances = self.router(x).softmax(-1)
        best, chosen = chances.max(-1)
        out = torch.zeros(len(x), 1)
        for i, expert in enumerate(self.experts):
            mine = chosen == i
            if mine.any():  # the other experts do no work for these rows
                trust = best[mine] / best[mine].detach()  # 1, and it trains the router
                out[mine] = expert(x[mine]) * trust[:, None]
        crowding = EXPERTS * (chances.mean(0) ** 2).sum()  # 1.0 if all are equally busy
        return out, chosen, crowding


def batch(n):
    task = torch.randint(0, len(TASKS), (n,))
    a, b = torch.rand(2, n) * 2 - 1
    y = torch.stack([f(a, b) for f in TASKS.values()])[task, torch.arange(n)]
    x = torch.cat([nn.functional.one_hot(task, 4), a[:, None], b[:, None]], dim=1)
    return x, y, task


if __name__ == "__main__":
    model = Experts(6)
    optimizer = torch.optim.Adam(model.parameters(), lr=3e-3)
    for _ in range(3000):
        x, y, _ = batch(512)
        guess, _, crowding = model(x)
        loss = nn.functional.mse_loss(guess[:, 0], y) + 0.01 * crowding
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()

    x, y, task = batch(4000)
    guess, chosen, _ = model(x)
    print("which expert gets which task, in %")
    print(" " * 10 + "".join(f"{i + 1:5}" for i in range(EXPERTS)) + "   typical miss")
    for t, name in enumerate(TASKS):
        share = torch.bincount(chosen[task == t], minlength=EXPERTS) / (task == t).sum()
        miss = (guess[:, 0] - y)[task == t].pow(2).mean().sqrt()
        cells = "".join(f"{s * 100:5.0f}" for s in share)
        print(f"{name:10}{cells}   {miss:.3f}")
    count = [sum(p.numel() for p in m.parameters()) for m in (model, model.experts[0])]
    router = sum(p.numel() for p in model.router.parameters())
    print(f"\n{count[0]:,} weights in the file, {count[1] + router} used for each row")
