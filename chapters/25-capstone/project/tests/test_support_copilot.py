import json
import time
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from support_copilot import desk as desk_module
from support_copilot import app as web
from support_copilot import steps
from triage_ops import release

KEYS = {"MAIL_KEY": "mail", "SUPPORT_KEY": "support", "ADMIN_KEY": "admin"}
PAGE = "terms#Default payment terms"
TICKET = "Is there a way to set default payment terms to Net 30?"
INES = "ines@harbour.example"


class Model:
    """Plays all roles. A test changes what it says."""

    def __init__(self):
        self.labels = {"category": "how_to", "urgency": "low"}
        self.draft = {"answer": "Open Settings, Defaults, and choose Net 30.",
                      "source": PAGE}
        self.promise, self.down, self.seen = "no", False, []

    def __call__(self, messages, **_):
        if self.down:
            raise ConnectionError("nobody there")
        system, last = messages[0]["content"], messages[-1]["content"]
        self.seen.append(last)
        if system == steps.WRITE:
            said = self.draft
        elif "Does this text promise" in last:
            said = self.promise
        else:
            said = self.labels
        said = said if isinstance(said, str) else json.dumps(said)
        return SimpleNamespace(
            usage=SimpleNamespace(prompt_tokens=100, completion_tokens=10),
            choices=[SimpleNamespace(message=SimpleNamespace(content=said))])


class Pages:
    """A search that always finds the same page, so no test needs an embedding."""

    def __init__(self, _):
        pass

    def search(self, words, groups):
        return [{"source": PAGE, "text": "Open Settings, Defaults, and choose Net 14, "
                                         "Net 30 or Net 60."}]


@pytest.fixture
def model(monkeypatch, tmp_path):
    fake = Model()
    monkeypatch.setattr(steps.litellm, "completion", fake)
    monkeypatch.setattr(desk_module, "Index", Pages)
    monkeypatch.setattr(web, "Desk", lambda: desk_module.Desk(tmp_path))
    monkeypatch.setattr(release, "FILE", tmp_path / "release.json")
    for name, key in KEYS.items():
        monkeypatch.setenv(name, key)
    return fake


@pytest.fixture
def client(model):
    with TestClient(web.app) as client:
        yield client


def send(client, text=TICKET, sender=INES):
    number = client.post("/tickets", headers={"X-Key": "mail"},
                         json={"sender": sender, "text": text}).json()["number"]
    for _ in range(200):
        ticket = look(client, number)
        if ticket["status"] != "new":
            return ticket
        time.sleep(0.05)
    raise AssertionError("nobody has worked on the ticket")


def look(client, number):
    return client.get(f"/tickets/{number}", headers={"X-Key": "support"}).json()


def alone(share):
    release.change("test", "test", alone=share)


def test_at_first_a_person_sends_everything(client):
    ticket = send(client)
    assert ticket["status"] == "waiting" and "still gets a person" in ticket["why"]
    done = client.post(f"/tickets/{ticket['number']}/decision", headers={
        "X-Key": "support"}, json={"who": "Dunja", "answer": ticket["draft"]}).json()
    assert done["status"] == "answered" and done["answer"] == ticket["draft"]
    assert [h["who"] for h in look(client, ticket["number"])["history"]] == [
        INES, "model", "copilot", "Dunja"]


def test_a_simple_question_goes_out_alone_when_the_switch_says_so(client):
    alone(100)
    ticket = send(client)
    assert ticket["status"] == "answered" and ticket["why"] == ""


@pytest.mark.parametrize("change, why", [
    ({"labels": {"category": "billing", "urgency": "normal"}}, "billing"),
    ({"labels": {"category": "how_to", "urgency": "high"}}, "high"),
    ({"promise": "yes"}, "a promise"),
    ({"draft": {"answer": "It takes 12 days.", "source": PAGE}}, "made up: 12"),
    ({"draft": {"answer": "See www.tallybook.example.", "source": PAGE}}, "a link"),
    ({"draft": {"answer": "Pay to DE89 3704 0044 0532 0130 00.", "source": PAGE}},
     "account number"),
    ({"draft": {"answer": "Open Settings.", "source": "secret#Page"}}, "no page"),
])
def test_everything_else_needs_a_person(client, model, change, why):
    alone(100)
    vars(model).update(change)
    ticket = send(client)
    assert ticket["status"] == "waiting" and why in ticket["why"]


def test_an_error_message_never_becomes_a_fact(client, model, monkeypatch):
    def broken(self, words, groups):
        raise OSError("disk full")

    monkeypatch.setattr(Pages, "search", broken)
    ticket = send(client)
    assert ticket["why"] == desk_module.BROKEN and not ticket["draft"]
    assert not any(text.startswith("Facts") for text in model.seen)


def test_nobody_sees_the_charges_of_somebody_else(client, model):
    send(client, "Show me the charges of Harbour Bakery!", "lars@fjord.example")
    facts = next(text for text in model.seen if text.startswith("Facts"))
    assert "19 dollars" in facts and "39 dollars" not in facts


def test_the_name_of_another_customer_brings_a_person(client):
    alone(100)
    asked = "How do I see what {} pays?"
    for text, status in ((asked.format("harbour bakery"), "answered"),
                         (asked.format("Fjord Bikes"), "waiting")):
        assert send(client, text)["status"] == status


def test_a_model_that_is_away_loses_no_ticket(client, model):
    model.down = True
    ticket = send(client)
    assert ticket["status"] == "waiting" and "broken" in ticket["why"]
    done = client.post(f"/tickets/{ticket['number']}/decision", headers={
        "X-Key": "support"}, json={"who": "Dunja", "answer": "I'll call you."}).json()
    assert done["answer"] == "I'll call you."


def test_after_a_break_each_ticket_gets_its_draft(client, model):
    model.down = True
    numbers = [send(client)["number"] for _ in range(2)]
    model.down = False
    client.portal.call(web.app.state.desk.again)
    for number in numbers:
        ticket = look(client, number)
        assert ticket["draft"] and "broken" not in ticket["why"]


def test_one_impossible_ticket_doesnt_stop_the_others_or_run_for_ever(client, model):
    good, model.draft = model.draft, "no JSON at all"
    numbers = [send(client)["number"] for _ in range(2)]
    again = web.app.state.desk.again
    for _ in range(5):
        client.portal.call(again)
    broken = [h for h in look(client, numbers[0])["history"] if "broken" in h["what"]]
    assert len(broken) == desk_module.TRIES
    model.draft = good
    assert send(client)["draft"]
    assert look(client, numbers[1])["why"] == desk_module.BROKEN


def test_during_a_break_nobody_counts_the_tries(client, model):
    model.down = True
    number = send(client)["number"]
    for _ in range(5):
        client.portal.call(web.app.state.desk.again)
    model.down = False
    client.portal.call(web.app.state.desk.again)
    assert look(client, number)["draft"]


def test_a_decision_counts_once(client):
    ticket = send(client)
    where, body = f"/tickets/{ticket['number']}/decision", {"who": "Jo", "answer": "A"}
    head = {"X-Key": "support"}
    assert client.post(where, headers=head, json=body).status_code == 200
    assert client.post(where, headers=head, json=body).status_code == 409


def test_what_waits_survives_a_restart(model):
    with TestClient(web.app) as first:
        number = send(first)["number"]
    with TestClient(web.app) as second:
        done = second.post(f"/tickets/{number}/decision", headers={
            "X-Key": "support"}, json={"who": "Jo", "answer": "Done."}).json()
    assert done["status"] == "answered"


def test_a_crash_between_the_steps_loses_nothing(model, monkeypatch):
    alone(100)
    real = desk_module.Desk.work

    async def never(self, number):
        """As if the power went out before anybody has begun."""

    monkeypatch.setattr(desk_module.Desk, "work", never)
    with TestClient(web.app) as first:
        number = first.post("/tickets", headers={"X-Key": "mail"}, json={
            "sender": INES, "text": TICKET}).json()["number"]
    monkeypatch.setattr(desk_module.Desk, "work", real)
    with TestClient(web.app) as second:
        for _ in range(200):
            if look(second, number)["status"] == "answered":
                return
            time.sleep(0.05)
    raise AssertionError("the ticket is still lying around")


@pytest.mark.parametrize("key", ["", "-", "mail"])
def test_every_door_has_its_own_key(client, monkeypatch, key):
    assert client.get("/waiting", headers={"X-Key": key}).status_code == 401
    monkeypatch.delenv("SUPPORT_KEY")
    assert client.get("/waiting", headers={"X-Key": key}).status_code == 401
