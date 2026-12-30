import importlib
from datetime import datetime, timedelta, timezone

import httpx
import openai
import pytest
from fastapi.testclient import TestClient

GOOD = {"supplier": "Rad & Tat GmbH", "number": "RT-2041", "net": 260.0, "vat": 49.4,
        "total": 309.4, "iban": "DE89370400440532013000"}
MAIL = ("Invoice RT-2041 from Rad & Tat GmbH. Net 260.00, VAT 49.40, total 309.40 EUR. "
        "Pay to DE89 3704 0044 0532 0130 00 by 30 June.")


@pytest.fixture
def world(tmp_path, monkeypatch):
    """The service with an empty ledger, and a model that says what we want."""
    monkeypatch.setenv("INVOICE_DATA", str(tmp_path))
    from invoice_pipeline import app, flow
    importlib.reload(flow)
    answers = [GOOD]

    def read(state):
        if isinstance(answers[0], Exception):
            raise answers[0]
        return {"invoice": answers[min(state.get("tries", 0), len(answers) - 1)],
                "tries": state.get("tries", 0) + 1}
    monkeypatch.setattr(flow, "read", read)
    importlib.reload(app)
    with TestClient(app.app) as client:
        yield client, answers, flow


def send(client, text=MAIL):
    return client.post("/mails", json={"text": text}).json()


def decide(client, run, ok, user="marek"):
    return client.post(f"/runs/{run}/decision", json={"ok": ok},
                       headers={"x-user": user})


def test_a_new_account_waits_for_a_person_and_then_it_is_known(world):
    client, _, _ = world
    first = send(client)
    assert first["status"] == "waiting" and first["for"] == "marek"
    assert decide(client, first["id"], True).json()["status"].startswith("posted")
    second = send(client, MAIL + " A copy for you.")  # same number, another mail
    assert second["status"] == "already posted"


def test_the_same_mail_twice_is_one_run(world):
    client, _, _ = world
    assert send(client)["id"] == send(client)["id"]


def test_a_rejected_invoice_is_not_paid(world):
    client, _, flow = world
    run = send(client)["id"]
    assert decide(client, run, False).json()["status"] == "rejected"
    assert flow.ledger().execute("SELECT count(*) FROM payments").fetchone() == (0,)
    assert decide(client, run, True).status_code == 409  # too late


def test_a_wrong_sum_is_read_again(world):
    client, answers, _ = world
    answers[:] = [GOOD | {"total": 390.4}, GOOD]
    assert send(client)["problems"] == []


def test_nobody_can_approve_a_wrong_sum(world):
    client, answers, _ = world
    answers[:] = [GOOD | {"total": 390.4}]
    run = send(client)
    assert "isn't 390.4" in run["problems"][0]
    assert decide(client, run["id"], True).json()["status"] == "rejected"


def test_only_approvers_decide(world):
    client, _, _ = world
    assert decide(client, send(client)["id"], True, "eve").status_code == 403


def test_an_iban_that_is_not_in_the_mail_stops(world):
    _, _, flow = world
    other = GOOD | {"iban": "FR1420041010050500013M02606"}
    assert flow.check({"invoice": other, "mail": MAIL})["problems"]


def test_the_next_one_is_asked_after_two_days(world):
    _, _, flow = world
    since = datetime(2026, 7, 6, tzinfo=timezone.utc)
    turns = [flow.whose_turn(since.isoformat(), since + timedelta(days=d))
             for d in (1, 3, 5, 30)]
    assert turns == ["marek", "camille", "jonas", "jonas"]


def test_a_model_that_is_away_stops_the_run_and_not_the_service(world, monkeypatch):
    client, answers, flow = world
    away = httpx.Request("POST", "http://localhost")
    answers[0] = openai.APITimeoutError(away)
    reply = client.post("/mails", json={"text": MAIL})
    assert reply.status_code == 503 and "again" in reply.json()["detail"]
    answers[0] = GOOD
    assert send(client)["status"] == "waiting"


@pytest.mark.llm
def test_a_real_mail(tmp_path, monkeypatch):
    monkeypatch.setenv("INVOICE_DATA", str(tmp_path))
    from invoice_pipeline import flow
    importlib.reload(flow)
    state = flow.read({"mail": MAIL})
    assert state["invoice"]["number"] == "RT-2041"
    assert flow.check(state | {"mail": MAIL})["problems"] == []
