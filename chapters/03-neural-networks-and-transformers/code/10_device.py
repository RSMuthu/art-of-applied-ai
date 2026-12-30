"""Production problem 4: it runs on the laptop and crashes on the server."""

import io

import numpy as np
import torch
from torch import nn


def attempt(name, action):
    try:
        print(f"{name}: ok, {action()}")
    except (RuntimeError, TypeError) as error:
        reason = str(error).splitlines()[0][:150]
        print(f"{name}:\n    {type(error).__name__}: {reason}")


def pick_device():
    if torch.cuda.is_available():
        return "cuda"
    return "mps" if torch.backends.mps.is_available() else "cpu"


device = pick_device()
model = nn.Linear(3, 1).to(device)
row = np.array([[0.2, 0.5, 0.1]])  # numpy counts in float64, PyTorch in float32
print("this machine has:", device, "\n")

attempt("1. model on the GPU, data on the CPU", lambda: model(torch.ones(1, 3)))
attempt("2. float64 row on the GPU", lambda: model(torch.tensor(row, device=device)))
attempt("3. float64 row on a server's CPU",
        lambda: model.to("cpu")(torch.tensor(row)))


def score(model, row):
    weight = next(model.parameters())  # ask the model where it lives, and in what type
    return model(torch.as_tensor(row, dtype=weight.dtype, device=weight.device)).shape


attempt("\nfix: follow the model", lambda: score(model.to(device), row))

file = io.BytesIO()
torch.save(model.state_dict(), file)
file.seek(0)
weights = torch.load(file, map_location="cpu", weights_only=True)
print("fix: load anywhere:", {k: str(v.device) for k, v in weights.items()})
