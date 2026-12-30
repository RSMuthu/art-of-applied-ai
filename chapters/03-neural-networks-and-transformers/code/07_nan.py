"""Production problem 1: training runs for a while, then the loss turns into NaN."""

import torch
from torch import nn

torch.set_num_threads(1)  # faster for models this small

def train(limit=None, steps=400):
    """Learn to add up ten amounts. Every 100th batch has one list typed in cents."""
    torch.manual_seed(0)
    read = nn.RNN(1, 32, nonlinearity="relu", batch_first=True)
    answer = nn.Linear(32, 1)
    weights = [*read.parameters(), *answer.parameters()]
    optimizer = torch.optim.SGD(weights, lr=0.003)
    log = []
    for step in range(steps):
        x = torch.rand(32, 10, 1)
        if step % 100 == 99:
            x[0] *= 100
        loss = nn.functional.mse_loss(answer(read(x)[0][:, -1]), x.sum(1))
        optimizer.zero_grad()
        loss.backward()
        size = nn.utils.clip_grad_norm_(weights, limit or float("inf"))
        optimizer.step()
        log.append((step, loss.item(), size.item()))
    return log


if __name__ == "__main__":
    for limit in (None, 5.0):
        print(f"gradient limit: {limit}")
        for step, loss, size in train(limit):
            if step in (0, 50, 98, 99, 100, 101, 199, 200, 398):
                print(f"  step {step:3}  loss {loss:12.4g}  gradient size {size:10.4g}")
