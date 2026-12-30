import json
import sqlite3
import sys
from datetime import datetime, timedelta
from importlib import import_module
from pathlib import Path

import pytest

CODE = Path(__file__).parents[1] / "code"
SNIPPETS = sorted(CODE.glob("[0-9]*.py"))
GOOD = "def minutes(start, end):\n" \
       "    a, b = [int(t[:-3]) * 60 + int(t[-2:]) for t in (start, end)]\n" \
       "    return (b - a) % 1440"


@pytest.fixture
def load(monkeypatch):
    """Import snippets by name. Other chapters have files with the same numbers."""
    monkeypatch.syspath_prepend(str(CODE))
    yield import_module
    for name in ["broken", "tickets", "workshop", *(p.stem for p in SNIPPETS)]:
        sys.modules.pop(name, None)


@pytest.mark.parametrize("path", SNIPPETS, ids=lambda p: p.stem)
def test_every_snippet_has_a_clean_capture(path):
    out = path.with_suffix(".out.txt").read_text()
    assert out.strip() and "Traceback" not in out


def test_every_broken_function_fails_a_check_that_the_loop_can_see(load):
    judge = load("workshop").judge
    for name, (code, checks) in load("broken").TASKS.items():
        assert judge(code, name, checks[:-1]), name


def test_the_judge_gives_the_input_and_both_values(load):
    judge, tasks = load("workshop").judge, load("broken").TASKS
    code, checks = tasks["minutes"]
    assert "minutes('22:30', '06:15') should be 465, and it's -975" in judge(
        code, "minutes", checks)
    assert judge(GOOD, "minutes", checks) == []
    assert judge("def minutes(a, b):\n    while True: pass", "minutes", checks[:1])
    assert judge("import os", "minutes", checks[:1])


def test_the_loop_ends_when_nothing_fails(load, monkeypatch):
    m = load("01_the_loop")
    code, checks = load("broken").TASKS["minutes"]
    answers = iter(["no code here", f"```python\n{GOOD}\n```"])
    monkeypatch.setattr(m, "ask", lambda prompt: next(answers))
    failures = [f for _, f in m.repair("minutes", code, checks)]
    assert len(failures) == 3 and failures[0] and failures[1] and not failures[2]


def test_every_way_out_is_taken(load):
    m = load("02_stop")
    reasons = {m.loop(attempts)[2].split()[0] for attempts in m.LOOPS.values()}
    assert reasons == {"done:", "no", "too", "the"}


def test_a_second_run_goes_on_where_the_first_one_ended(load, monkeypatch, tmp_path):
    m = load("04_progress")
    worked = []
    monkeypatch.setattr(m, "work_on", lambda name, _: worked.append(name) or "code")
    m.fresh_start(tmp_path / "p.json", stop_after=5)
    assert len(json.loads((tmp_path / "p.json").read_text())) == 5
    assert len(m.fresh_start(tmp_path / "p.json")) == 12
    assert len(worked) == len(set(worked)) == 12


def test_a_job_comes_back_when_its_lease_ends(load):
    m = load("05_schedule")
    db = sqlite3.connect(":memory:", isolation_level=None)
    db.execute("CREATE TABLE jobs (name PRIMARY KEY, due, worker, until, done "
               "DEFAULT 0)")
    now = datetime(2026, 7, 6, 6)
    db.execute("INSERT INTO jobs (name, due) VALUES ('mails', ?)", (str(now),))
    assert m.claim(db, "A", now - timedelta(minutes=1)) is None
    assert m.claim(db, "A", now) == "mails"
    assert m.claim(db, "B", now + timedelta(minutes=9)) is None
    assert m.claim(db, "B", now + timedelta(minutes=10)) == "mails"
    assert not m.finish(db, "A", "mails") and m.finish(db, "B", "mails")
    assert m.claim(db, "A", now + timedelta(hours=1)) is None


def test_the_exam_has_mails_that_the_practice_does_not(load):
    m = load("tickets")
    assert not {mail for mail, _ in m.PRACTICE} & {mail for mail, _ in m.EXAM}
    assert {team for _, team in m.ALL} == set(m.TEAMS)


def test_only_the_best_round_shows_a_swing(load):
    m = load("08_swings")
    history = [["a"], ["b"], ["a"], ["b"]]
    assert not m.compare_with_last(history) and m.compare_with_best(history)


def test_a_claim_can_only_be_won_once(load):
    m = load("11_two_loops")
    assert sorted(job for _, job in m.run(m.one_claim_each)) == list(range(m.JOBS))


@pytest.mark.llm
def test_the_model_repairs_the_easy_one(load):
    code, checks = load("broken").TASKS["minutes"]  # as in the capture
    *_, (_, failures) = load("01_the_loop").repair("minutes", code, checks[:-1])
    assert not failures
