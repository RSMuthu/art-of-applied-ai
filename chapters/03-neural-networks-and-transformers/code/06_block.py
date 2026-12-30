"""What turns attention into a transformer block: position, a way around, and a norm."""

import torch
from torch import nn

torch.set_num_threads(1)  # faster for models this small
SIZE, WORDS, LENGTH = 64, 10, 8


class Block(nn.Module):
    def __init__(self, size=SIZE, heads=4, around=True):
        super().__init__()
        self.around = around  # add each result to what came in, don't replace it
        self.norm1, self.norm2 = nn.LayerNorm(size), nn.LayerNorm(size)
        self.listen = nn.MultiheadAttention(size, heads, batch_first=True)
        self.think = nn.Sequential(
            nn.Linear(size, 4 * size), nn.GELU(), nn.Linear(4 * size, size))

    def forward(self, x):
        y = self.norm1(x)
        y = self.listen(y, y, y, need_weights=False)[0]
        x = x + y if self.around else y
        y = self.think(self.norm2(x))
        return x + y if self.around else y


def stack(depth, around):
    return nn.Sequential(*(Block(around=around) for _ in range(depth)))


def alike(depth, around):
    """How similar 16 different words are after the stack. 1.0 means all the same."""
    torch.manual_seed(0)
    x = nn.functional.normalize(stack(depth, around)(torch.randn(8, 16, SIZE)), dim=-1)
    return (((x @ x.transpose(1, 2)).sum((1, 2)) - 16) / (16 * 15)).mean().item()


def learn(depth, around, steps=300):
    """Train the stack to write 8 words backwards, and score it on 500 new rows."""
    torch.manual_seed(0)
    meaning, place = nn.Embedding(WORDS, SIZE), nn.Embedding(LENGTH, SIZE)
    model = nn.Sequential(stack(depth, around), nn.Linear(SIZE, WORDS))
    everything = nn.ModuleList([meaning, place, model]).parameters()
    optimizer = torch.optim.Adam(everything, lr=1e-3)
    for step in range(steps + 1):
        x = torch.randint(0, WORDS, (32 if step < steps else 500, LENGTH))
        guess = model(meaning(x) + place.weight)
        if step == steps:
            return (guess.argmax(-1) == x.flip(1)).float().mean().item()
        loss = nn.functional.cross_entropy(guess.flatten(0, 1), x.flip(1).flatten())
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()


if __name__ == "__main__":
    torch.manual_seed(0)
    meaning, place, block = nn.Embedding(3, SIZE), nn.Embedding(3, SIZE), Block()
    paid = []
    for words in ([0, 1, 2], [2, 1, 0]):  # client paid bank, bank paid client
        x = meaning(torch.tensor([words]))
        paid.append((block(x)[0, 1], block(x + place.weight)[0, 1]))
    print("'paid' in 'client paid bank' and in 'bank paid client'")
    for i, name in enumerate(("meaning only", "meaning + position")):
        print(f"  {name:18} {(paid[0][i] - paid[1][i]).norm():.3f} apart")

    print("\n          words alike after the stack    says 8 words backwards")
    print("blocks    replace        add             replace        add")
    for n in (1, 4, 8):
        a, b = (alike(n, around) for around in (False, True))
        c, d = (learn(n, around) for around in (False, True))
        print(f"{n:6}    {a:7.2f}    {b:7.2f}             {c:7.0%}    {d:7.0%}")

    size = sum(p.numel() for p in Block(768, 12).parameters())
    print(f"\none block at the size of the smallest GPT-2: {size:,} weights")
