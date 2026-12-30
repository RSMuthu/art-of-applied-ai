import json
import subprocess
import sys
from importlib import import_module
from pathlib import Path
from types import SimpleNamespace

import pytest

CODE = Path(__file__).parents[1] / "code"
SNIPPETS = sorted(CODE.glob("[0-9]*.py"))
SAME_AGAIN = [p for p in SNIPPETS if p.stem != "02_same_job"]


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


@pytest.mark.parametrize("path", SAME_AGAIN, ids=lambda p: p.stem)
def test_snippets_without_a_model_print_the_same_again(path):
    run = subprocess.run([sys.executable, path], capture_output=True, text=True,
                         timeout=300)
    assert run.stdout == path.with_suffix(".out.txt").read_text()


def test_a_wall_only_removes(load):
    m = load("01_constraints")
    assert m.left(m.OPTIONS, []) == set(m.OPTIONS)
    assert m.left(m.OPTIONS, m.WALLS.values()) < set(m.OPTIONS)


def test_the_workflow_never_sends_back_an_order_that_isnt_there(load, monkeypatch):
    m = load("02_same_job")
    form = {"wants": "to send something back", "order": "9999"}
    monkeypatch.setattr(m, "call", lambda *a, **k: SimpleNamespace(
        content=json.dumps(form)))
    assert m.workflow("Take it back!") == ("person", "")
    form["order"] = "4820"
    assert m.workflow("Take it back!") == ("return", "4820")


def test_a_fuller_server_has_a_longer_line(load):
    m = load("04_waiting")
    lines = [m.waits(load, 5_000) for load in (0.5, 0.9, 0.99)]
    middle = [line[len(line) // 2] for line in lines]
    assert middle == sorted(middle) and middle[0] == 0


def test_two_gpus_even_for_one_token(load):
    m = load("05_rent_or_call")
    assert m.rented(1, m.SPEED) == 2 * m.FILE["gpu"]["hour"] * m.MONTH + m.PERSON


def test_a_mood_isnt_a_decision(load):
    m = load("06_decisions")
    assert m.problems("# 1. We use it\n\nStatus: sort of agreed\n", [])


def test_more_judged_answers_notice_more(load):
    m = load("07_is_it_worse")
    seen = [sum(m.chances(n, 0.92)[:m.limit(n) + 1]) for n in (50, 200, 1000)]
    assert seen == sorted(seen)
    assert sum(m.chances(200, 0.95)) == pytest.approx(1)


def test_the_fuse_closes_again_after_a_minute(load):
    m, state = load("08_outage"), {}
    for now in range(5):
        m.second_model_and_fuse(state, now)
    assert m.second_model_and_fuse(state, 30)[1] == 0  # nobody asks the dead model
    assert m.second_model_and_fuse(state, 64)[1] == 1  # one call, to see if it's back


@pytest.mark.parametrize("source, found", [
    ("import litellm", {"gateway"}), ("from openai import OpenAI", {"openai"}),
    ("url = base + '/api/chat'", {"/api/chat"}), ("import json", set())])
def test_the_side_doors(load, source, found):
    assert load("10_side_doors").doors(source) == found


@pytest.mark.llm
def test_the_workflow_answers_the_easy_mail(load):
    m = load("02_same_job")
    mail, wanted = m.MAILS[2]
    assert m.workflow(mail) == wanted
