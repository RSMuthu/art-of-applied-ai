import json
import runpy
import sys
from pathlib import Path

import pytest

CODE = Path(__file__).parents[1] / "code"
SNIPPETS = sorted(CODE.glob("[0-9]*.py"))


def load(name):
    sys.path.insert(0, str(CODE))  # 05 and 06 import cases.py, which sits next to them
    try:
        return runpy.run_path(str(CODE / name))
    finally:
        sys.path.remove(str(CODE))


@pytest.mark.parametrize("path", SNIPPETS, ids=lambda p: p.stem)
def test_every_snippet_has_a_clean_capture(path):
    out = path.with_suffix(".out.txt").read_text()
    assert out.strip() and "Traceback" not in out


@pytest.mark.parametrize("kind, answer, reply, ok", [
    ("easy", "billing", "Billing", True),
    ("easy", "billing", "billing, not a bug", False),
    ("medium", 1240, "1.240,00 EUR", True),
    ("medium", 27.5, "It was 27,50", True),
    ("hard", 7, "10 days minus 3 is\n7", True),
    ("hard", 7, "7 of 10", False),
    ("hard", 7, "I don't know", False)])
def test_the_check(kind, answer, reply, ok):
    assert load("cases.py")["right"]({"kind": kind, "answer": answer}, reply) is ok


def test_the_captured_run_has_every_case_for_every_model():
    results = json.loads((CODE / "results.json").read_text())
    assert len(results) == 3 and all(len(rows) == 30 for rows in results.values())


def test_more_cases_give_a_narrower_range():
    interval = load("02_how_many.py")["interval"]
    (a, b), (c, d) = interval(24, 30), interval(240, 300)
    assert d - c < (b - a) / 2 and a < 0.8 < b


def test_frontier_drops_a_model_that_is_beaten_on_both():
    models = [("small", 0.8, 1), ("large", 0.9, 9), ("slow", 0.8, 5)]
    assert load("04_frontier.py")["frontier"](models) == models[:2]


def test_the_router_never_uses_the_result_of_the_case_itself():
    import numpy as np
    m = load("05_router.py")
    vectors = np.array([[1, 0], [0.9, 0.1], [0.8, 0.2], [0, 1], [0.1, 0.9]], float)
    assert m["route"](vectors, [False, True, True, True, True], 0, k=2) == m["SMALL"]
    assert m["route"](vectors, [False, True, True, True, True], 1, k=2) == m["LARGE"]


def test_the_gate_compares_case_by_case():
    assert load("06_gate.py")["compare"]([1, 1, 0], [1, 0, 1]) == ([2], [1])


def test_leaked_cases_are_found():
    leaked = load("07_leak.py")["leaked"]
    assert leaked([("a", 1), ("b", 2)], [("b", 2), ("c", 3)]) == ["b"]


@pytest.mark.llm
def test_the_judge_sees_a_plain_mistake():
    better = load("03_judge.py")["better"]
    assert better("How much is 5% of 1,000 euros?", "50 euros", "900 euros") == "A"
