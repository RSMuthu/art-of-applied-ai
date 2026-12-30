import json
import sqlite3
import time
from types import SimpleNamespace

import pytest
from triage import core
from triage_ops import gate, labels, release, watch
from triage_ops.store import DAY, Store

TICKETS = [{"id": f"T{n}", "text": f"ticket {n}", "category": "bug", "urgency": "high"}
           for n in range(6)]


@pytest.fixture(autouse=True)
def own_file(tmp_path, monkeypatch):
    monkeypatch.setattr(release, "FILE", tmp_path / "release.json")


def answers(monkeypatch, bad=()):
    """A model that's right, apart from the versions in `bad`."""
    calls = []

    def classify(text, version):
        calls.append(version)
        return SimpleNamespace(category="billing" if version in bad else "bug",
                               urgency="high", prompt_tokens=500, completion_tokens=14)
    monkeypatch.setattr(core, "classify", classify)
    return calls


def test_a_customer_keeps_the_version():
    now = release.change("me", "try it", canary="v2", percent=20)
    people = [f"c{n}" for n in range(500)]
    first = {p for p in people if release.version_for(p, now) == "v2"}
    more = release.change("me", "looks good", percent=50)
    second = {p for p in people if release.version_for(p, more) == "v2"}
    assert 60 < len(first) < 140 and first < second


def test_a_change_needs_a_known_mode_and_leaves_a_trace():
    with pytest.raises(ValueError):
        release.change("me", "oops", mode="of")
    release.change("me", "model is down", mode="rules")
    assert release.load()["history"][-1]["why"] == "model is down"


def test_the_bad_version_is_taken_back(monkeypatch):
    answers(monkeypatch, bad=["v3"])
    store = Store()
    release.change("me", "in a hurry", canary="v3", percent=50)
    for n in range(24):
        got = labels.label("it's broken", f"c{n}", store)
        if got["category"] != "bug":
            store.correct(got["id"], "bug", "high")
    assert "Took v3 back" in watch.look(store)
    assert release.load()["canary"] is None


def test_two_good_versions_stay(monkeypatch):
    answers(monkeypatch)
    store = Store()
    release.change("me", "try it", canary="v2", percent=50)
    for n in range(24):
        labels.label("it's broken", f"c{n}", store)
    assert "Not sure" in watch.look(store)


def test_luck_is_fishers_test():
    assert watch.luck(0, 10, 0, 10) == 1
    assert watch.luck(1, 10, 9, 10) == pytest.approx(0.00055, abs=0.0001)


def test_a_dead_model_and_the_switch(monkeypatch):
    def dead(text, version):
        raise ConnectionError
    monkeypatch.setattr(core, "classify", dead)
    store = Store()
    got = labels.label("I was charged twice, please refund today", "c1", store)
    assert (got["category"], got["urgency"], got["who"]) == ("billing", "high", "rules")
    release.change("me", "by hand", mode="off")
    assert labels.label("hello", "c1", store)["who"] == "person"


def test_a_customer_with_a_loop_gets_the_rules(monkeypatch):
    calls, store = answers(monkeypatch), Store()
    monkeypatch.setattr(labels, "TOKENS_A_DAY", 1000)
    who = [labels.label("it's broken", "loop", store)["who"] for _ in range(4)]
    assert who == ["model", "model", "rules", "rules"] and len(calls) == 2
    assert labels.label("it's broken", "other", store)["who"] == "model"


def test_the_gate_asks_only_once(monkeypatch):
    calls, db = answers(monkeypatch, bad=["v2"]), sqlite3.connect(":memory:")
    found = gate.check("v2", "v1", TICKETS, db)
    assert not found["ok"] and len(found["broken"]) == 6 and len(calls) == 12
    assert gate.check("v2", "v1", TICKETS, db)["calls"] == 0
    with pytest.raises(SystemExit):
        gate.check("v2", "v1", TICKETS, sqlite3.connect(":memory:"), most=3)


def test_words_go_and_numbers_stay():
    store, long_ago = Store(), time.time() - 31 * DAY
    answer = {"version": "v1", "who": "model", "category": "bug", "urgency": "low",
              "tokens_in": 1, "tokens_out": 1, "ms": 1}
    old = store.add("c1", "my secret", answer, now=long_ago)
    store.correct(old, "bug", "high")
    assert store.lessons() == [("my secret", "bug", "high")]
    store.clean()
    assert store.lessons() == [] and store.versions() == {"v1": (1, 1)}


def test_spans_have_numbers_but_no_words(monkeypatch):
    from opentelemetry.sdk.trace.export.in_memory_span_exporter import (
        InMemorySpanExporter)
    from triage_ops import tracing

    memory = InMemorySpanExporter()
    provider = tracing.start(memory)
    monkeypatch.setattr(core.litellm, "completion", None)
    tracing.instrument(lambda **_: SimpleNamespace(
        usage=SimpleNamespace(prompt_tokens=500, completion_tokens=14),
        choices=[SimpleNamespace(message=SimpleNamespace(
            content='{"category": "bug", "urgency": "low"}'))]))
    labels.label("my secret", "c1", Store())
    provider.force_flush()
    chat, ticket = memory.get_finished_spans()
    assert chat.parent.span_id == ticket.context.span_id
    assert chat.attributes["gen_ai.usage.input_tokens"] == 500
    assert "secret" not in json.dumps([dict(s.attributes) for s in (chat, ticket)])


def test_the_doors(monkeypatch, tmp_path):
    monkeypatch.setenv("TRIAGE_DB", str(tmp_path / "t.db"))
    monkeypatch.setenv("SUPPORT_KEY", "s")
    monkeypatch.delenv("ADMIN_KEY", raising=False)
    from fastapi.testclient import TestClient
    from triage_ops import app

    answers(monkeypatch)
    web, key = TestClient(app.app), {"X-Key": "s"}
    new = {"text": "it's broken", "customer": "bike-barn"}
    assert web.post("/tickets", json=new).status_code == 401
    got = web.post("/tickets", json=new, headers=key).json()
    right = {"category": "bug", "urgency": "low"}
    assert web.post(f"/tickets/{got['id']}/labels", json=right, headers=key).is_success
    assert web.post("/tickets/nope/labels", json=right, headers=key).status_code == 404
    off = {"who": "me", "why": "by hand", "mode": "off"}
    assert web.post("/switch", json=off, headers=key).status_code == 401  # no key set
    monkeypatch.setenv("ADMIN_KEY", "a")
    assert web.post("/switch", json=off, headers={"X-Key": "a"}).is_success
    assert web.get("/report", headers=key).json()["versions"] == {"v1": [1, 1]}
