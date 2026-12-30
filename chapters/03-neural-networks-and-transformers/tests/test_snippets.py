import re
import runpy
from pathlib import Path

import numpy as np
import pytest
import torch

CODE = Path(__file__).resolve().parent.parent / "code"


def load(name):
    return runpy.run_path(str(CODE / name))


@pytest.mark.parametrize("snippet", sorted(p.name for p in CODE.glob("[0-9]*.py")))
def test_every_snippet_has_a_clean_capture(snippet):
    text = (CODE / snippet.replace(".py", ".out.txt")).read_text()
    assert text.strip() and "Traceback" not in text and "OMP:" not in text


def test_one_neuron_fails_where_three_succeed(capsys):
    load("01_neuron.py")
    out = capsys.readouterr().out
    assert "best: 75% right" in out and "two layers: 100% right" in out


def test_our_gradients_match_pytorch():
    Value = load("02_backprop.py")["Value"]
    a, b = Value(3.0), Value(-2.0)
    ((a * b + a).relu() + a * a).backward()  # the relu is off, and a is used twice
    x, y = torch.tensor(3.0, requires_grad=True), torch.tensor(-2.0, requires_grad=True)
    ((x * y + x).relu() + x * x).backward()
    assert (a.grad, b.grad) == (x.grad.item(), y.grad.item())


def test_the_loop_beats_a_straight_line():
    code = load("03_pytorch_loop.py")
    assert code["right"](code["train"](32, steps=300)) > 0.9


def test_attention_reads_what_it_should_and_never_ahead():
    code = load("05_attention.py")
    x, ask = code["X"], code["ASK"]
    _, listen = code["attention"](x, ask, np.eye(4), np.eye(4), no_peeking=True)
    assert np.allclose(listen.sum(axis=1), 1) and np.allclose(np.triu(listen, 1), 0)
    assert code["WORDS"][listen[3].argmax()] == "invoice"


def test_words_stay_apart_only_with_a_way_around():
    alike = load("06_block.py")["alike"]
    assert alike(4, around=False) > 0.99 and alike(4, around=True) < 0.2


def test_one_bad_batch_kills_training_unless_gradients_are_limited():
    train = load("07_nan.py")["train"]
    assert np.isnan(train(steps=110)[-1][1])
    assert train(limit=5.0, steps=110)[-1][1] < 5


def test_overfitting_starts_early_and_the_best_weights_are_kept():
    log, (best, step, weights) = load("08_overfit.py")["train"](steps=300)
    assert step <= 100 and best < log[-1][2] and weights


def test_same_seed_same_result():
    train = load("09_seeds.py")["train"]
    assert train(seed=5) == train(seed=5) != train(seed=6)


def test_score_takes_a_numpy_row(capsys):
    load("10_device.py")
    assert "follow the model: ok" in capsys.readouterr().out


def test_attention_beats_one_vector_in_the_capture():
    out = (CODE / "04_bottleneck.out.txt").read_text()
    one, back = map(float, re.search(r"24 digits +(\S+)% +(\S+)%", out).groups())
    assert back - one > 30
