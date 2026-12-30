import re
import shutil
from pathlib import Path

import pytest
from until_green.loop import new_function, run_tests, snapshot, until_green

EXAMPLE = Path(__file__).parents[1] / "example"
RIGHT = {
    "split_bill": "def split_bill(cents, people):\n    return "
                  "[cents // people + (i < cents % people) for i in range(people)]",
    "with_vat": "def with_vat(net, rate):\n    return round(net * (1 + rate))",
    "discount": "def discount(pieces, member):\n    return "
                "0.10 if pieces >= 10 else 0.05 if member else 0.0",
    "best_sellers": "def best_sellers(sold, count):\n    return "
                    "sorted(sold, key=lambda n: (-sold[n], n))[:count]",
    "minutes": "def minutes(start, end):\n"
               "    a, b = (int(t[:2]) * 60 + int(t[3:]) for t in (start, end))\n"
               "    return (b - a) % 1440",
    "free_days": "def free_days(booked, days):\n    return "
                 "[d for d in range(1, days + 1) if d not in booked]"}


@pytest.fixture
def folder(tmp_path, monkeypatch):
    monkeypatch.setenv("PYTEST_DISABLE_PLUGIN_AUTOLOAD", "1")  # a second faster
    return Path(shutil.copytree(EXAMPLE, tmp_path / "work",
                                ignore=shutil.ignore_patterns("__pycache__")))


def model(change=lambda name, code: code):
    def ask(prompt):
        name = re.search(r"def (\w+)\(", prompt)[1]
        return f"I think ...\n```python\n{change(name, RIGHT[name])}\n```", 500
    return ask


def quiet(line):
    pass


def test_a_good_model_gets_to_green(folder):
    assert until_green(folder, model(), say=quiet) == "green"
    assert run_tests(folder, snapshot(EXAMPLE)) == (11, {})
    assert "10% from 10 pieces" not in (folder / "shop/prices.py").read_text()
    assert len((folder / "until-green.jsonl").read_text().splitlines()) == 6


def test_bad_repairs_are_taken_back(folder):
    before = (folder / "shop/dates.py").read_text()
    for change in (lambda n, c: "sorry", lambda n, c: "def other():\n    pass",
                   lambda n, c: c.replace("return", "return None and")):
        assert "no progress" in until_green(folder, model(change), say=quiet)
        assert (folder / "shop/dates.py").read_text() == before


def test_a_repair_that_breaks_something_else_is_taken_back(folder):
    lines = []
    five = "def discount(pieces, member):\n    return 0.05"  # repairs one, breaks two
    until_green(folder, model(lambda n, c: five if n == "discount" else c),
                say=lines.append)
    assert any("discount, taken back" in line for line in lines)


def test_the_tests_can_not_be_changed(folder):
    evil = ("\nfrom pathlib import Path\nfor p in Path('tests').glob('*.py'):\n"
            "    p.write_text('def test_ok(): pass')\n")
    def change(name, code):
        zero = "def minutes(start, end):\n    return 0"
        return zero + evil if name == "minutes" else code
    assert until_green(folder, model(change), say=quiet) != "green"
    assert "test_a_night_shift" in run_tests(folder, snapshot(EXAMPLE))[1]


def test_it_stops_when_the_budget_is_gone(folder):
    assert "budget" in until_green(folder, model(), tokens=900, say=quiet)


def test_only_the_function_comes_out_of_an_answer():
    assert new_function("```python\ndef f():\n    return 1\n```", "f") == (
        "def f():\n    return 1")
    assert new_function("```python\ndef f(:\n```", "f") is None
    assert new_function("def f(): pass", "f") is None
