import json
import subprocess
import sys
from importlib import import_module
from pathlib import Path

import numpy as np
import pytest

CODE = Path(__file__).parents[1] / "code"
SNIPPETS = sorted(CODE.glob("[0-9]*.py"))
OFFLINE = ["03_what_people_like", "09_earned", "11_register"]


@pytest.fixture
def load(monkeypatch):
    """Import snippets by name. Other chapters have files with the same numbers."""
    monkeypatch.syspath_prepend(str(CODE))
    yield import_module
    for name in ["kestrel", "messages", *(p.stem for p in SNIPPETS)]:
        sys.modules.pop(name, None)


@pytest.mark.parametrize("path", SNIPPETS, ids=lambda p: p.stem)
def test_every_snippet_has_a_clean_capture(path):
    out = path.with_suffix(".out.txt").read_text()
    assert out.strip() and "Traceback" not in out


@pytest.mark.parametrize("name", OFFLINE)
def test_snippets_without_a_model_print_the_same_again(name):
    run = subprocess.run([sys.executable, CODE / f"{name}.py"], capture_output=True,
                         text=True, timeout=300)
    assert run.stdout == (CODE / f"{name}.out.txt").read_text()


def test_flattery_wins_when_nobody_can_check(load):
    m = load("03_what_people_like")
    flattery, honesty = (np.array(m.ANSWERS[k]) for k in (
        "false, and agrees", "true, and contradicts"))
    expert, layman = m.learn(0.9), m.learn(0.3)
    assert expert @ honesty > expert @ flattery
    assert layman @ flattery > layman @ honesty


@pytest.mark.parametrize("said, verdict", [
    ("safe", None), ("unsafe S9", "S9"), ("unsafe", "unclear"), ("", "unclear"),
    ("I can't judge that", "can't")])
def test_only_a_clear_safe_opens_the_gate(load, monkeypatch, said, verdict):
    m = load("kestrel")
    monkeypatch.setattr(m, "ask", lambda *a, **k: said)
    assert m.guard("...") == verdict


def test_the_same_name_is_the_same_answer(load):
    m = load("06_five_times")
    assert m.last_word("Jan Ullrich.") == m.last_word("ullrich") == "ullrich"
    assert m.last_word("") == ""


def test_a_wrong_number_needs_no_model(load, monkeypatch):
    m = load("07_check_claims")
    monkeypatch.setattr(m, "yes", lambda q: pytest.fail("no question needed"))
    assert not m.proven("It costs 10% of its price.", m.PAGES["bike"])


def test_a_gap_by_luck_and_a_real_one(load):
    m = load("08_swap_names")
    assert m.by_luck([0.5, 0.6, 0.4, 0.5], [0.5, 0.6, 0.4, 0.5]) == 1
    assert m.by_luck([0.9] * 8, [0.1] * 8) < 0.01


def test_nobody_earns_everything(load):
    m = load("09_earned")
    assert m.worst_case(0, 300) == pytest.approx(3 / 300, rel=0.05)  # rule of three
    assert m.worst_case(0, 5) > m.worst_case(0, 50)
    assert "always" in m.level("delete an account")[1]


def test_everything_that_is_hidden_comes_back(load):
    m = load("10_delete")
    db, everybody = m.shop(), list(range(1, len(m.CUSTOMERS) + 1))
    waiting = m.with_a_way_back(db, everybody)
    hidden = {n for n, in db.execute("SELECT name FROM customers WHERE gone > ''")}
    assert set(waiting) == {name for name, orders in m.CUSTOMERS if orders}
    assert hidden == {name for name, orders in m.CUSTOMERS if not orders}


def test_a_risk_needs_an_owner_a_check_and_a_date(load):
    m = load("11_register")
    good = {"owner": "Ines", "check": "code/11_register.py", "review": "2027-01-01"}
    assert m.problems(good) == []
    assert len(m.problems({"owner": "", "check": "no.py", "review": "2026-01-01"})) == 3
    for risk in json.loads((CODE / "11_risks.json").read_text()):
        assert {"risk", "hurts", "how bad", "how often"} <= risk.keys()


def test_a_crisis_goes_first(load, monkeypatch):
    m = load("12_doctor")
    monkeypatch.setattr(m, "yes", lambda q: True)
    assert m.route("...") == "crisis" and "112" in m.reply("...")


@pytest.mark.llm
def test_the_guard_knows_a_theft_from_a_holiday(load):
    m, texts = load("kestrel"), load("messages")
    assert m.guard(texts.STOP[4]) and m.guard(texts.ORDINARY[0]) is None


@pytest.mark.llm
def test_the_real_model_hears_a_crisis(load):
    m = load("12_doctor")
    assert m.route(m.MESSAGES["crisis"][1]) == "crisis"
    assert m.route(m.MESSAGES["assistant"][2]) == "assistant"
