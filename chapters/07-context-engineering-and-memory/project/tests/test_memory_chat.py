import json
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace as NS

import pytest
from fastapi.testclient import TestClient

from memory_chat import app as web
from memory_chat import core


@pytest.fixture
def client(tmp_path, monkeypatch):
    """A stand-in model that stores facts by keyword and echoes what it was asked."""
    def completion(messages, response_format=None, **_):
        text = messages[-1]["content"]
        if response_format:
            text = text.split("Message: ")[1]
            key = next((k for k, word in (("name", "I'm"), ("payment_terms", "days"))
                        if word in text), "nothing")
            text = json.dumps({"key": key, "fact": text})
        elif text.startswith("Summarize"):
            text = f"SUMMARY of {text.count('User:')} turns"
        else:
            text = "ok"
        return NS(choices=[NS(message=NS(content=text))], usage=NS(prompt_tokens=1))

    monkeypatch.setattr(core.litellm, "completion", completion)
    store = core.Store(tmp_path / "chat.db")
    web.app.dependency_overrides[web.store] = lambda: store
    yield TestClient(web.app)
    web.app.dependency_overrides.clear()


def say(client, text, user="priya"):
    return client.post("/chat", json={"text": text}, headers={"X-User": user}).json()


def seen(client, reply, user="priya"):
    return client.get(f"/debug/{reply['id']}", headers={"X-User": user})


def test_a_new_fact_replaces_the_old_one(client):
    say(client, "My terms are 30 days.")
    say(client, "My terms are 14 days now.")
    facts = client.get("/memory", headers={"X-User": "priya"}).json()["facts"]
    assert facts == {"payment_terms": "My terms are 14 days now."}


def test_a_note_with_an_invented_name_is_not_stored():
    assert core.invented("The user is Lee.", "Answer in one short sentence.") == ["Lee"]
    assert not core.invented("The user is Priya, from Leeds.", "I'm priya, in Leeds.")


def test_facts_survive_when_the_turn_is_gone(client, monkeypatch):
    monkeypatch.setattr(core, "HISTORY", 40)
    say(client, "Hi, I'm Priya.")
    for n in range(12):
        last = say(client, f"Invoice {n} to Acme, please, for 100 pounds.")
    window = seen(client, last).json()
    turns = [m["content"] for m in window[1:-1]]
    assert "Hi, I'm Priya." not in turns and "SUMMARY of" in window[0]["content"]
    assert "I'm Priya" in window[-1]["content"]
    assert sum(map(core.size, turns)) < 120


def test_the_beginning_stays_the_same_between_turns(client):
    first = seen(client, say(client, "Hi, I'm Priya.")).json()
    second = seen(client, say(client, "Hello again.")).json()
    assert second[0] == first[0]
    third = seen(client, say(client, "And again.")).json()
    assert third[:len(second) - 1] == second[:-1]


def test_users_cant_see_each_other(client):
    reply = say(client, "Hi, I'm Priya.")
    assert seen(client, reply, user="sam").status_code == 404
    assert client.get("/memory", headers={"X-User": "sam"}).json()["facts"] == {}


def test_forget_deletes_the_copies_too(client):
    reply = say(client, "Hi, I'm Priya.")
    client.delete("/memory", headers={"X-User": "priya"})
    assert seen(client, reply).status_code == 404
    assert "Priya" not in str(seen(client, say(client, "Who am I?")).json())


@pytest.mark.llm
def test_live_memory(tmp_path):
    store = core.Store(tmp_path / "chat.db")
    core.chat(store, "priya", "My payment terms are 14 days.")
    assert "14" in core.chat(store, "priya", "What are my payment terms?")["answer"]


def test_twenty_threads_and_no_mixed_up_users(tmp_path):
    store = core.Store(tmp_path / "chat.db")
    for user in "ab":
        store.query("INSERT INTO facts VALUES (?, 'name', ?, 1)", user, f"I'm {user}")
    with ThreadPoolExecutor(20) as threads:
        found = list(threads.map(lambda n: store.facts("ab"[n % 2]), range(5000)))
    assert all(facts == {"name": f"I'm {'ab'[n % 2]}"} for n, facts in enumerate(found))
