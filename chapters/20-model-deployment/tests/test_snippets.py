import json
import subprocess
import sys
from importlib import import_module
from pathlib import Path
from types import SimpleNamespace

import pytest

CODE = Path(__file__).parents[1] / "code"
SNIPPETS = sorted(CODE.glob("[0-9]*.py"))
SAME_AGAIN = ["03_free_seats", "04_pages", "07_rush_hour", "08_long_and_short"]


@pytest.fixture
def load(monkeypatch):
    """Import snippets by name. Other chapters have files with the same numbers."""
    monkeypatch.syspath_prepend(str(CODE))
    yield import_module
    for path in SNIPPETS:
        sys.modules.pop(path.stem, None)


@pytest.mark.parametrize("path", SNIPPETS, ids=lambda p: p.stem)
def test_every_snippet_has_a_clean_capture(path):
    out = path.with_suffix(".out.txt").read_text()
    assert out.strip() and "Traceback" not in out


@pytest.mark.parametrize("name", SAME_AGAIN)
def test_the_simulations_give_the_same_numbers_again(name):
    run = subprocess.run([sys.executable, CODE / f"{name}.py"], capture_output=True,
                         text=True, check=True)
    assert run.stdout == (CODE / f"{name}.out.txt").read_text()


def test_nobody_gets_lost_on_the_way(load):
    seats, pieces = load("03_free_seats"), load("08_long_and_short")
    line = seats.requests()
    assert {len(seats.run(line, bus)[0]) for bus in (True, False)} == {len(line)}
    done = pieces.run(pieces.requests(100), 512)
    assert len(done) == 100 and all(seat["left"] == 0 for seat in done)


def test_a_full_card_is_full(load):
    pages = load("04_pages")
    room = 10 * 1000 * pages.PER_TOKEN + 1e-9
    assert pages.fits([1000] * 20, room, lambda n: n) == 10


def test_a_rule_that_never_reacts_never_gets_help(load):
    rush = load("07_rush_hour")
    longest, gone = rush.morning(lambda *_: 0, 120)
    assert longest > 1000 and gone == rush.END


def test_a_limit_between_two_questions(load, monkeypatch):
    """Two pairs: one with the same direction, one at a right angle."""
    same = load("06_same_question")
    vectors = [[1.0, 0], [2, 0], [1, 0], [0, 3]]
    monkeypatch.setattr(same.litellm, "embedding", lambda **_: SimpleNamespace(
        data=[{"embedding": v} for v in vectors]))
    assert same.close([("a", "b"), ("c", "d")]).round(6).tolist() == [1, 0]


def test_the_clock_stops_at_the_first_piece_with_text(load, monkeypatch):
    word = load("09_first_word")

    def parts(**_):
        for text in ("", "Yes", "."):
            word.time.sleep(0.02)
            yield SimpleNamespace(choices=[SimpleNamespace(
                delta=SimpleNamespace(content=text))])
    monkeypatch.setattr(word.litellm, "completion", parts)
    first, last = word.clocks("", "?", 5)
    assert 0.04 <= first < last


def test_the_price_list_is_long_enough_to_notice(load):
    assert len(load("09_first_word").PAGES) > 6000


def test_all_labels_begin_differently(load):
    """05_bits only looks at the first token of each label."""
    pytest.importorskip("mlx.core", exc_type=ImportError)  # a Mac with a GPU
    bits = load("05_bits")
    assert len(bits.TICKETS) == 40 and len({name[:3] for name in bits.LABELS}) == 5
    assert {json.dumps(t["category"]) for t in bits.TICKETS} <= {
        json.dumps(name) for name in bits.LABELS}


@pytest.mark.llm
def test_the_same_list_is_read_only_once(load):
    word = load("09_first_word")
    rules = f"{word.time.time_ns()}\n{word.RULES}{word.PAGES}"
    first, _ = word.clocks(rules, "How much is bike 7?", 5)
    again, _ = word.clocks(rules, "How much is bike 9?", 5)
    assert again < first / 3


@pytest.mark.llm
def test_one_small_word_and_still_close(load):
    same = load("06_same_question")
    norway = "Do you ship to Norway?", "Do you ship from Norway?"
    assert same.close([norway])[0] > 0.95
