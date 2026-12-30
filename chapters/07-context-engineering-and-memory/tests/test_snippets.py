import runpy
import sys
from pathlib import Path

import numpy as np
import pytest

CODE = Path(__file__).parents[1] / "code"
SNIPPETS = sorted(CODE.glob("[0-9]*.py"))
sys.path.insert(0, str(CODE))


def load(name):
    return runpy.run_path(str(CODE / name))


@pytest.mark.parametrize("path", SNIPPETS, ids=lambda p: p.stem)
def test_every_snippet_has_a_clean_capture(path):
    out = path.with_suffix(".out.txt").read_text()
    assert out.strip() and "Traceback" not in out


def test_the_window_never_overflows_and_keeps_the_newest():
    m = load("01_budget.py")
    history = [f"turn {n} " + "x" * 90 for n in range(50)]
    for rules in ("short", "long " * 300):  # long rules leave less for the documents
        window = m["build"](rules, ["a fact"], ["d" * 700] * 5, history, "question?")
        used = sum(m["size"](part) for parts in window.values() for part in parts)
        assert used + m["ANSWER"] <= m["WINDOW"]
        assert window["history"] == history[-len(window["history"]):] != []


def test_too_many_instructions_are_an_error():
    with pytest.raises(ValueError):
        load("01_budget.py")["build"]("x" * 9000, [], [], [], "question?")


def test_a_note_may_only_use_names_that_were_said():
    invented = load("05_what_to_keep.py")["invented"]
    assert invented("The user is Lee.", "One short sentence, please.") == ["Lee"]
    assert invented("The terms are 14 days.", "From now on 14 days, not 30.") == []


def test_a_new_fact_replaces_the_old_and_forget_deletes(monkeypatch):
    m = load("04_long_term.py")
    scope = m["remember"].__globals__
    monkeypatch.setitem(scope, "embed", lambda *_: np.array([1.0, 0.0]))
    m["remember"]("priya", "terms", "30 days")
    m["remember"]("priya", "terms", "14 days")
    m["remember"]("sam", "terms", "60 days")
    assert [fact for *_, fact in m["recall"]("priya", "terms?")] == ["14 days"]
    m["forget"]("priya")
    assert m["recall"]("priya", "terms?") == [] != m["recall"]("sam", "terms?")


def test_the_stable_layout_only_changes_at_the_end(monkeypatch):
    clock = iter(range(100))  # two real readings can fall into the same microsecond
    monkeypatch.setattr("time.time_ns", lambda: next(clock))
    m = load("06_layout.py")
    chat = [{"role": "user", "content": "hi"}, {"role": "assistant", "content": "yes"},
            {"role": "user", "content": "go"}]
    a, b = m["stable_first"](1, chat), m["stable_first"](2, chat)
    assert a[:-1] == b[:-1] and a[-1] != b[-1]
    assert m["clock_first"](1, chat)[0] != m["clock_first"](1, chat)[0]


@pytest.mark.llm
def test_facts_keep_what_recent_turns_lose():
    m = load("02_four_memories.py")
    notes, _ = m["facts"](m["TURNS"])
    assert "Priya" in notes and "14" in notes
