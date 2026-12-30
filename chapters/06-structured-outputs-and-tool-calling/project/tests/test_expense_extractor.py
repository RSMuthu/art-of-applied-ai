import json
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from types import SimpleNamespace as NS

import pytest
from fastapi.testclient import TestClient

from expense_extractor import app as web
from expense_extractor import core

RECEIPT = "Dinner, Hotel Adler, 2026-01-22, 1.240,00 EUR"
TODAY = date(2026, 6, 30)
GOOD = {"vendor": "Hotel Adler", "total": 1240.0, "currency": "EUR",
        "date": "2026-01-22", "category": "meals"}


@pytest.fixture
def model(monkeypatch):
    """Answers from a list, in place of the model. Keeps what was sent."""
    answers, sent = [], []

    def completion(**request):
        sent.append([dict(m) for m in request["messages"]])
        answer = answers.pop(0)
        calls = [NS(id=str(n), function=NS(name=name, arguments=json.dumps(arguments)))
                 for n, (name, arguments) in enumerate(answer)] if isinstance(
                     answer, list) else None
        content = answer if isinstance(answer, str) else json.dumps(answer)
        message = NS(content=content, tool_calls=calls,
                     model_dump=lambda **_: {"role": "assistant", "content": ""})
        return NS(choices=[NS(message=message, finish_reason=finish[0])])

    finish = ["stop"]
    monkeypatch.setattr(core.litellm, "completion", completion)
    return NS(answers=answers, sent=sent, finish=finish)


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(core, "date", type("Day", (date,), {
        "today": classmethod(lambda cls: TODAY)}))
    store = core.Store(tmp_path / "e.db")
    web.app.dependency_overrides[web.store] = lambda: store
    yield TestClient(web.app)
    web.app.dependency_overrides.clear()


def test_numbers_in_both_styles():
    assert core.numbers("1.240,00 EUR or 1,240.50 or 45") == {1240.0, 1240.5, 45.0}


def test_a_wrong_total_goes_back_to_the_model(model):
    model.answers += [GOOD | {"total": 1.24}, GOOD]
    assert core.extract(RECEIPT, TODAY).total == 1240
    assert "1.24 isn't on the receipt" in model.sent[1][-1]["content"]


def test_gives_up_after_three_tries(model):
    model.answers += [GOOD | {"date": "2062-01-22"}] * 3
    with pytest.raises(core.NeedsAPerson, match="2062"):
        core.extract(RECEIPT, TODAY)


def test_a_cut_off_answer_is_not_parsed(model):
    model.answers += ['{"vendor": "Hot']
    model.finish[0] = "length"
    with pytest.raises(core.NeedsAPerson, match="max_tokens"):
        core.extract(RECEIPT, TODAY)


def test_the_same_key_stores_one_expense(model, client):
    model.answers += [GOOD]  # one answer, so a second model call would fail
    first, second = (client.post("/expenses", json={"text": RECEIPT},
                                 headers={"Idempotency-Key": "expense-1042"}).json()
                     for _ in range(2))
    assert first["expense"] == second["expense"] == GOOD
    assert (first["repeated"], second["repeated"]) == (False, True)
    assert first["policy"] == {"eur": 1240.0, "limit_eur": 60, "allowed": False}


def test_a_key_cant_be_reused_for_another_receipt(model, client):
    model.answers += [GOOD]
    key = {"Idempotency-Key": "expense-1042"}
    client.post("/expenses", json={"text": RECEIPT}, headers=key)
    assert client.post("/expenses", json={"text": "other"}, headers=key).status_code == 409


def test_the_key_is_required(client):
    assert client.post("/expenses", json={"text": RECEIPT}).status_code == 422


def test_ask_survives_a_bad_call(model, tmp_path):
    store = core.Store(tmp_path / "e.db")
    store.add("k", RECEIPT, core.Expense.model_validate(
        GOOD, context={"receipt": RECEIPT, "today": TODAY}))
    model.answers += [[("delete_all", {})],
                      [("sum_expenses", {"category": "meals", "month": "2026-01"})], "Done"]
    calls = core.ask("How much for meals in January?", store)["calls"]
    assert "KeyError" in calls[0]["result"]["error"]
    assert calls[1]["result"] == {"count": 1, "total_eur": 1240.0}


@pytest.mark.llm
def test_live_receipt():
    got = core.extract(RECEIPT, TODAY)
    assert (got.total, got.currency, str(got.date)) == (1240.0, "EUR", "2026-01-22")


def test_twenty_threads_read_the_right_row(tmp_path):
    """Without the lock in Store, about one read in five was wrong."""
    store = core.Store(tmp_path / "e.db")
    store.add("k", RECEIPT, core.Expense.model_validate(GOOD, context={
        "receipt": RECEIPT, "today": TODAY}))
    with ThreadPoolExecutor(20) as threads:
        rows = list(threads.map(lambda _: store.get("k")[0], range(5000)))
    assert set(rows) == {RECEIPT}
