import torch

from tiny_gpt.data import batch, encode
from tiny_gpt.model import TinyGPT
from tiny_gpt.train import longest_copy, loss_of, pair_loss, real_words

TEXT = "the cat sat on the mat. " * 40
LETTERS = sorted(set(TEXT))


def test_the_answer_is_the_text_moved_on_by_one_letter():
    x, y = batch(encode(TEXT, LETTERS), 4, 16, torch.Generator().manual_seed(0))
    assert x.shape == y.shape == (4, 16)
    assert torch.equal(x[:, 1:], y[:, :-1])


def test_a_letter_never_changes_what_the_model_said_before_it():
    model = TinyGPT(len(LETTERS), length=16).eval()
    x, _ = batch(encode(TEXT, LETTERS), 1, 16, torch.Generator().manual_seed(0))
    changed = x.clone()
    changed[0, -1] = (x[0, -1] + 1) % len(LETTERS)
    before, after = model(x), model(changed)
    assert torch.allclose(before[0, :-1], after[0, :-1], atol=1e-5)
    assert not torch.allclose(before[0, -1], after[0, -1], atol=1e-5)


def test_it_learns_a_short_text_and_beats_counting_pairs():
    torch.manual_seed(0)
    ids, dice = encode(TEXT, LETTERS), torch.Generator().manual_seed(0)
    model = TinyGPT(len(LETTERS), length=16, size=32, blocks=2, dropout=0.0)
    optimizer = torch.optim.AdamW(model.parameters(), lr=3e-3)
    for _ in range(150):
        loss = loss_of(model, *batch(ids, 16, 16, dice))
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
    assert loss.item() < pair_loss(ids, ids, len(LETTERS)) / 2
    wrote = model.write(encode("the ", LETTERS)[None], 40, temperature=0.1)
    text = "".join(LETTERS[i] for i in wrote[0].tolist())
    assert "cat sat on the mat" in text


def test_longest_copy_finds_a_stretch_in_the_middle():
    assert longest_copy("xx cat sat yy", "the cat sat down") == 9
    assert longest_copy("zzz", "abc") == 0


def test_real_words_counts_only_known_words():
    assert real_words("The cat zzq", {"the", "cat"}) == 2 / 3
    assert real_words("!!", {"the"}) == 0
