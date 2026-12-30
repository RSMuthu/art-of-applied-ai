import runpy
import sqlite3
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

import pytest

CODE = Path(__file__).parents[1] / "code"
SNIPPETS = sorted(CODE.glob("[0-9]*.py"))


def load(name):
    for module in ("llm", "mails"):  # other chapters have files with these names
        sys.modules.pop(module, None)
    sys.path.insert(0, str(CODE))
    try:
        return runpy.run_path(str(CODE / name))
    finally:
        sys.path.remove(str(CODE))


@pytest.mark.parametrize("path", SNIPPETS, ids=lambda p: p.stem)
def test_every_snippet_has_a_clean_capture(path):
    out = path.with_suffix(".out.txt").read_text()
    assert out.strip() and "Traceback" not in out


def test_five_good_steps_are_one_bad_chain():
    chain = load("01_five_steps.py")["chain"]
    assert chain(5) == pytest.approx(0.774, abs=0.001)
    assert chain(5) < chain(5, 2) < chain(5, 3) < 1


def test_the_gate_lets_every_right_invoice_through():
    m = load("02_chain.py")
    for mail, right in m["INVOICES"]:
        assert m["problems"](m["Invoice"](**right), mail) == [], right["number"]


@pytest.mark.parametrize("change, word", [
    ({"total": 1450.0}, "isn't"), ({"number": "2026/181"}, "no number"),
    ({"iban": "FR1420041010050500013M02660"}, "check digits"),
    ({"iban": "DE89370400440532013000"}, "isn't in the mail")])
def test_the_gate_stops_a_wrong_one(change, word):
    m = load("02_chain.py")
    mail, right = next(i for i in m["INVOICES"] if i[1]["number"] == "2026/118")
    assert word in " ".join(m["problems"](m["Invoice"](**right | change), mail))


def test_a_vote_takes_the_answer_that_comes_most_often():
    m = load("04_vote.py")
    texts = iter(["= 776", "24\n= 800.00 euros", "= 1,776.5", "no idea", "= 776"])
    m["attempt"].__globals__["ask"] = lambda *_, **__: next(texts)
    answers = m["attempts"]("How much?", 5, at_once=1)
    assert answers == [776, 800, 1776.5, None, 776] and m["vote"](answers) == (776, 2)


def test_the_notes_name_the_problem():
    notes = load("05_evaluator.py")["notes"]
    good = "Please send us a corrected invoice RT-2041 until 10 July. Accounts, Kestrel"
    assert notes(good, "RT-2041") == []
    bad = notes("Sorry, there's a problem. [Your name]" + " word" * 60, "RT-2041")
    changes = " ".join(change for _, change in bad)
    assert len(bad) == 5 and "66 words" in changes
    assert '"Sorry"' in changes and '"[Your name]"' in changes


def test_the_journal_goes_on_after_a_crash(tmp_path):
    command = [sys.executable, CODE / "06_journal.py", tmp_path / "journal.db"]
    assert subprocess.run([*command, "ask for approval"]).returncode == 1
    second = subprocess.run(command, capture_output=True, text=True).stdout
    assert second.count("already done") == 2 and second.count("done") == 4


def test_a_rejected_invoice_is_never_posted():
    out = (CODE / "08_approval.out.txt").read_text()
    assert out.count("posted 59,040.00") == 1 and "posted 8,900.00" not in out


def test_a_key_stops_the_second_payment():
    m = load("09_duplicates.py")
    db = m["ledger"]()
    for table in ("plain", "once"):
        for _ in range(2):
            m["post"](db, table, "INV-1", 100.0)
    assert db.execute("SELECT count(*) FROM plain").fetchone() == (2,)
    assert db.execute("SELECT count(*) FROM once").fetchone() == (1,)
    with pytest.raises(sqlite3.IntegrityError):
        db.execute("INSERT INTO once VALUES ('INV-1', 5)")


def test_a_request_moves_on_and_then_ends_safely():
    m = load("11_waiting.py")
    start = datetime(2026, 7, 6, 9)
    request = m["Request"]("MZ-311", start)
    m["tick"](request, start + timedelta(hours=47))
    assert request.level == 0
    for day in range(2, 21):
        m["tick"](request, start + timedelta(days=day))
    assert len(request.log) == 3 and "nothing is paid" in request.log[-1]


@pytest.mark.llm
def test_the_model_reads_a_simple_invoice():
    m = load("02_chain.py")
    mail, right = m["INVOICES"][0]
    assert m["problems"](m["read"](mail), mail) == []
