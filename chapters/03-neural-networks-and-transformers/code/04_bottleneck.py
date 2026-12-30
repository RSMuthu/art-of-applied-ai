"""Say a list of digits backwards: from one vector, then looking back at each digit."""

import torch
from torch import nn

torch.set_num_threads(1)  # faster for a model this small
SIZE, STOP = 64, 10  # digits 0-9, and 10 means "your turn"


class Reverser(nn.Module):
    def __init__(self, look_back):
        super().__init__()
        self.look_back = look_back
        self.embed = nn.Embedding(11, SIZE)
        self.read = nn.GRU(SIZE, SIZE, batch_first=True)
        self.write = nn.GRU(SIZE, SIZE, batch_first=True)
        self.answer = nn.Linear(2 * SIZE, 10)

    def forward(self, digits, target):
        notes, summary = self.read(self.embed(digits))  # a note per digit, one summary
        start = torch.full_like(digits[:, :1], STOP)
        said = torch.cat([start, target[:, :-1]], dim=1)  # what it has written so far
        states, _ = self.write(self.embed(said), summary)
        listen = (states @ notes.transpose(1, 2)).softmax(dim=-1)  # which note helps?
        found = listen @ notes if self.look_back else torch.zeros_like(states)
        return self.answer(torch.cat([states, found], dim=-1)), listen


def batch(n, length, dice):
    digits = torch.randint(0, 10, (n, length), generator=dice)
    return digits, digits.flip(1)


def train(look_back, steps=2000):
    torch.manual_seed(0)
    dice = torch.Generator().manual_seed(1)
    model = Reverser(look_back)
    optimizer = torch.optim.Adam(model.parameters(), lr=3e-3)
    for _ in range(steps):
        length = int(torch.randint(2, 25, (1,), generator=dice))
        digits, target = batch(64, length, dice)
        guess, _ = model(digits, target)
        loss = nn.functional.cross_entropy(guess.flatten(0, 1), target.flatten())
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
    return model


if __name__ == "__main__":
    one, attention = train(False), train(True)
    print("digits right   one vector   looking back")
    dice = torch.Generator().manual_seed(2)
    for length in (4, 8, 12, 16, 20, 24):
        digits, target = batch(1000, length, dice)
        rates = [(m(digits, target)[0].argmax(-1) == target).float().mean().item()
                 for m in (one, attention)]
        print(f"  {length:2} digits      {rates[0]:6.1%}         {rates[1]:6.1%}")

    digits, target = batch(1, 8, dice)
    listen = attention(digits, target)[1][0]
    print("\nwhich digit it looks at, in % (rows: what it writes)")
    print("      " + "".join(f"{d:4}" for d in digits[0].tolist()))
    for digit, row in zip(target[0].tolist(), listen):
        print(f"{digit:4}  " + "".join(f"{p:4.0f}" for p in (row * 100).tolist()))
