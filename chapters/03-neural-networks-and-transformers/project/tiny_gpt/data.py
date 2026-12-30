"""Tiny Shakespeare: 1,115,394 characters from the plays, in one public-domain file.

The first call downloads it (1.1 MB) to data/, which git ignores. Andrej Karpathy put
the file together for char-rnn, https://github.com/karpathy/char-rnn.
"""

import hashlib
import urllib.request
from pathlib import Path

import torch

DATA = Path(__file__).resolve().parents[1] / "data"
URL = ("https://raw.githubusercontent.com/karpathy/char-rnn/master/data/"
       "tinyshakespeare/input.txt")
SHA256 = "86c4e6aa9db7c042ec79f339dcb96d42b0075e16b8fc2e86bf0ca57e2dc565ed"


def load():
    path = DATA / "tinyshakespeare.txt"
    if not path.exists():
        DATA.mkdir(exist_ok=True)
        urllib.request.urlretrieve(URL, path)
    if hashlib.sha256(path.read_bytes()).hexdigest() != SHA256:
        raise SystemExit(f"{path} is not the file this project was tested with")
    return path.read_text(encoding="utf-8")


def encode(text, letters):
    number = {letter: i for i, letter in enumerate(letters)}
    return torch.tensor([number[letter] for letter in text])


def batch(ids, rows, length, dice):
    """Random stretches of the text, and the same stretches moved on by one letter."""
    starts = torch.randint(len(ids) - length, (rows, 1), generator=dice)
    x = ids[starts + torch.arange(length + 1)]
    return x[:, :-1], x[:, 1:]
