import random
import sqlite3
import subprocess
import sys
import time
from importlib import import_module
from pathlib import Path

import pytest

CODE = Path(__file__).parents[1] / "code"
SNIPPETS = sorted(CODE.glob("[0-9]*.py"))
SAME_AGAIN = ["06_keep", "08_canary", "11_spend"]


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


def test_each_part_changes_the_version(load):
    version = load("01_version").version
    prompt = {"system": "a", "examples": [], "temperature": 0, "max_tokens": 60}
    others = [prompt | {"system": "b"}, prompt | {"temperature": 1}]
    names = [version(p, "x") for p in (prompt, *others)] + [version(prompt, "y")]
    assert len(set(names)) == 4
    assert version(prompt | {"owner": "me"}, "x") == names[0]  # doesn't change an answer


def test_a_span_knows_its_parent_and_survives_an_error(load):
    traced = load("traced")
    traced.SPANS.clear()
    with pytest.raises(ValueError), traced.span("outer"):
        with traced.span("first"):
            pass
        with traced.span("second"):
            raise ValueError
    first, second, outer = traced.SPANS
    assert first["parent"] == second["parent"] == outer["id"]
    assert second["error"] == outer["error"] == "ValueError"
    assert traced.inside.get() is None and len({s["trace"] for s in traced.SPANS}) == 1


def test_words_go_after_a_month(load):
    store, now = load("06_keep"), time.time()
    db = store.open_store()
    span = {"id": "s", "trace": "t", "ms": 5, "ticket": "secret"}
    store.keep(db, span, "bakery", now - 31 * store.DAY)
    store.clean(db, now)
    assert not db.execute("SELECT * FROM words").fetchall()
    assert "secret" not in str(db.execute("SELECT * FROM numbers").fetchall())


def test_the_gate_asks_only_for_what_is_new(load):
    gate, db, asked = load("07_gate"), sqlite3.connect(":memory:"), []
    tickets = [{"id": str(n), "text": "x", "category": "bug", "urgency": "low"}
               for n in range(4)]

    def ask(prompt, text):
        asked.append(prompt["system"])
        return ["bug", "low" if prompt["system"] == "a" else "high"]

    old, new = {"system": "a"}, {"system": "b"}
    before, _ = gate.results(old, "x", tickets, ask, db)
    after, _ = gate.results(new, "x", tickets, ask, db)
    assert gate.results(old, "x", tickets, ask, db)[1] == 0 and len(asked) == 8
    assert gate.results(old, "other weights", tickets, ask, db)[1] == 4
    assert gate.compare(tickets, before, after) == (4, 0, [], ["0", "1", "2", "3"])
    with pytest.raises(RuntimeError):
        gate.results({"system": "c"}, "x", tickets, ask, db, most=2)


def test_the_canary_grows_and_keeps_its_customers(load):
    canary = load("08_canary")
    people = [f"c{n}" for n in range(500)]
    small, large = ({p for p in people if canary.gets_new(p, n)} for n in (10, 50))
    assert small < large and 25 < len(small) < 80
    assert not canary.surely_worse(25, 100, 26, 100)
    assert canary.surely_worse(25, 100, 60, 100)


def test_the_cap_stops_the_loop(load):
    spend = load("11_spend")
    calls = list(spend.month(random.Random(1), cap=6))
    by_day = spend.Counter()
    for day, _, tenant, _, dollars in calls:
        by_day[tenant, day] += dollars
    assert max(by_day.values()) <= 6 < spend.table(calls, 2)[spend.LOOP]


def test_the_switch_and_the_dead_server(load, tmp_path, monkeypatch):
    switch, file = load("12_switch"), tmp_path / "s.json"

    def dead(ticket, server=None):
        raise ConnectionError
    monkeypatch.setattr(switch, "model", dead)
    file.write_text('{"labels": "model"}')
    found = switch.label("I was charged twice, please refund today", file)
    assert found == ("billing", "high", "rules, after ConnectionError")
    file.write_text('{"labels": "off"}')
    assert switch.label("hello", file)[2] == "a person"


def test_new_words_were_not_there_before(load):
    new = load("14_new_questions")
    before = ["my invoice is late", "an invoice and a card"]
    now = ["the card is gone", "which card", "a new card", "the invoice"]
    assert new.new_words(now, before) == ["card (3)"]


@pytest.mark.llm
def test_the_trace_of_a_real_ticket(load):
    traced = load("traced")
    traced.SPANS.clear()
    whole = traced.handle("How do I add my company logo to the invoice?")
    names = [s["name"] for s in traced.SPANS]
    assert names == ["label", "search", "write", "ticket"] and whole["result"]
    assert traced.SPANS[1]["result"] == "Your logo"
