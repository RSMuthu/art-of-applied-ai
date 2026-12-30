"""The same gradients from PyTorch, then the four lines that train every model."""

import torch
from torch import nn

def payments(n, seed):
    """Normal payments sit in the middle of (hour, amount). The rest is unusual."""
    points = torch.rand(n, 2, generator=torch.Generator().manual_seed(seed)) * 2 - 1
    return points, (points.norm(dim=1) > 0.75).float()


def train(neurons, steps=1500):
    torch.manual_seed(0)
    x, y = payments(500, seed=1)
    model = nn.Sequential(nn.Linear(2, neurons), nn.ReLU(), nn.Linear(neurons, 1))
    step_down = torch.optim.SGD(model.parameters(), lr=0.5)
    for _ in range(steps):
        guess = model(x).squeeze(1)  # 1. forward
        loss = nn.functional.binary_cross_entropy_with_logits(guess, y)  # 2. loss
        step_down.zero_grad()  # forget the last step's gradients
        loss.backward()  # 3. backward
        step_down.step()  # 4. step
    return model


def right(model):
    x, y = payments(5000, seed=2)
    return ((model(x).squeeze(1) > 0) == y.bool()).float().mean().item()


if __name__ == "__main__":
    w = torch.tensor(3.0, requires_grad=True)
    b = torch.tensor(-1.0, requires_grad=True)
    for call in ("first", "second"):
        error = (w * 2.0 + b - 9.0) ** 2
        error.backward()
        print(f"{call} backward: w {w.grad}, b {b.grad}")

    y = payments(5000, seed=2)[1].mean().item()
    print(f"\nalways saying 'unusual': {y:.1%} right")
    for neurons in (1, 2, 3, 4, 8, 32):
        model = train(neurons)
        size = sum(p.numel() for p in model.parameters())
        print(f"{neurons:2} hidden neurons, {size:3} weights: {right(model):.1%}")
