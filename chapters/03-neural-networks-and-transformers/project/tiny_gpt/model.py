"""A GPT small enough to train on a laptop."""

import torch
from torch import nn
from torch.nn import functional as F


class Block(nn.Module):
    def __init__(self, size, heads, dropout):
        super().__init__()
        self.heads, self.dropout = heads, dropout
        self.norm1, self.norm2 = nn.LayerNorm(size), nn.LayerNorm(size)
        self.ask_answer_carry = nn.Linear(size, 3 * size)
        self.join = nn.Linear(size, size)
        self.think = nn.Sequential(nn.Linear(size, 4 * size), nn.GELU(),
                                   nn.Linear(4 * size, size), nn.Dropout(dropout))

    def forward(self, x):
        rows, length, size = x.shape
        q, k, v = (part.view(rows, length, self.heads, -1).transpose(1, 2)
                   for part in self.ask_answer_carry(self.norm1(x)).chunk(3, dim=-1))
        heard = F.scaled_dot_product_attention(  # section 5's function, in fast code
            q, k, v, is_causal=True, dropout_p=self.dropout if self.training else 0.0)
        x = x + self.join(heard.transpose(1, 2).reshape(rows, length, size))
        return x + self.think(self.norm2(x))


class TinyGPT(nn.Module):
    def __init__(self, letters, length=128, size=128, blocks=5, heads=4, dropout=0.1):
        super().__init__()
        self.length = length
        self.meaning = nn.Embedding(letters, size)
        self.place = nn.Embedding(length, size)
        self.blocks = nn.Sequential(
            *(Block(size, heads, dropout) for _ in range(blocks)))
        self.norm, self.answer = nn.LayerNorm(size), nn.Linear(size, letters)

    def forward(self, ids):
        places = torch.arange(ids.shape[1], device=ids.device)
        x = self.meaning(ids) + self.place(places)
        return self.answer(self.norm(self.blocks(x)))

    @torch.no_grad()
    def write(self, ids, count, temperature=0.8):
        """Pick a letter, add it, and ask again."""
        self.eval()
        for _ in range(count):  # ponytail: no KV cache, chapter 4 adds one
            scores = self(ids[:, -self.length:])[:, -1] / temperature
            ids = torch.cat([ids, scores.softmax(-1).multinomial(1)], dim=1)
        self.train()
        return ids
