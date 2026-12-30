import re
import runpy
from pathlib import Path

import numpy as np
import pytest
import torch

CODE = Path(__file__).resolve().parent.parent / "code"


def load(name):
    return runpy.run_path(str(CODE / name))


def capture(name):
    return (CODE / name.replace(".py", ".out.txt")).read_text()


@pytest.mark.parametrize("snippet", sorted(p.name for p in CODE.glob("[0-9]*.py")))
def test_every_snippet_has_a_clean_capture(snippet):
    text = capture(snippet)
    assert text.strip() and "Traceback" not in text and "OMP:" not in text


def test_tokenizer_learns_the_common_word_and_loses_nothing():
    bpe = load("01_bpe.py")
    rules = bpe["learn"]("the cat and the dog and the bird " * 50, merges=6)
    assert " the" in {a + b for a, b in rules}
    text = "the über-cat\n12"  # letters it never saw stay single
    assert "".join(bpe["encode"](text, rules)) == text


def test_cache_changes_the_speed_and_not_the_words():
    kv = load("05_kv_cache.py")
    prompt = kv["steady"](np.random.default_rng(1).normal(size=(12, kv["SIZE"])))
    slow, _, _ = kv["write"](prompt, 8, cache=False)
    fast, _, kept = kv["write"](prompt, 8, cache=True)
    np.testing.assert_allclose(slow, fast)
    assert len(kept[0][0]) == 12 + 8 - 1  # the last word hasn't been read yet


def test_temperature_and_top_p():
    reshape = load("07_sampling.py")["reshape"]
    odds = np.log([0.5, 0.3, 0.2])
    np.testing.assert_allclose(reshape(odds), [0.5, 0.3, 0.2])
    cold = reshape(odds, temperature=0.5)
    np.testing.assert_allclose(cold, np.array([25, 9, 4]) / 38)
    np.testing.assert_allclose(reshape(odds, top_p=0.6), [0.625, 0.375, 0])


def test_memory_matches_the_downloaded_file():
    memory = load("10_memory.py")
    assert memory["weights_gb"](8.03e9, 4.9) == pytest.approx(4.9, abs=0.05)
    assert memory["cache_gb"](32768, 64, 8, 128) == pytest.approx(8.59, abs=0.01)


def test_rounding_uses_the_steps_it_has():
    quantize = load("11_quantize.py")["quantize"]
    weights = torch.randn(64, generator=torch.Generator().manual_seed(0))
    small = quantize(weights, 4)
    assert max(len(block.unique()) for block in small.view(-1, 32)) <= 15
    step = weights.view(-1, 32).abs().amax(1, keepdim=True) / 7
    assert ((small - weights).view(-1, 32).abs() <= step / 2 + 1e-6).all()


def test_fewer_bits_break_whole_sums_first():
    table = capture("11_quantize.py")
    rows = re.findall(r"^ +(\d+) .*? ([\d.]+)% +([\d.]+)%", table, re.M)
    digits, sums = ({int(r[0]): float(r[i]) for r in rows} for i in (1, 2))
    assert digits[8] > 99 and sums[8] > 99
    assert digits[4] > 90 and sums[4] < 85


def test_cut_loop_keeps_text_until_it_repeats():
    cut = load("13_repeats.py")["cut_loop"]
    assert cut("a\nb\na\nb\na\nb") == "a\nb\na\nb"
    assert cut("one\ntwo") == "one\ntwo"


@pytest.mark.llm
@pytest.mark.parametrize("snippet", [
    "02_tokens.py", "03_letters.py", "04_base_or_chat.py", "07_sampling.py",
    "08_context.py"])
def test_quick_snippets_run(snippet, capsys):
    runpy.run_path(str(CODE / snippet), run_name="__main__")
    assert capsys.readouterr().out.strip()
