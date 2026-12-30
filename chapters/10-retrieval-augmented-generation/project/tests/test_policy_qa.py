import json
import os

import numpy as np
import pytest
from fastapi.testclient import TestClient

from policy_qa import app as web
from policy_qa import core
from policy_qa import eval as scoring

PAGE = """---
title: {title}
access: {access}
valid_from: {start}
valid_to: {end}
---

## Rule

{text}
"""
TODAY = "2026-06-01"


@pytest.fixture
def index(monkeypatch, tmp_path):
    """Four small pages, and a stand-in model that knows five words."""
    known = ["vacation", "lyon", "days", "close", "laptop"]
    calls = []

    def embed(texts, kind):
        calls.append(len(texts))
        rows = np.array([[t.lower().count(w) + 0.01 for w in known] for t in texts])
        return rows / np.linalg.norm(rows, axis=1, keepdims=True)

    monkeypatch.setattr(core, "embed", embed)
    monkeypatch.setattr(core, "relevance", lambda question, text: 0.5)
    for name, access, start, end, text in (
            ("new", "all", "2026-01-01", "open", "You get 28 vacation days."),
            ("old", "all", "2025-01-01", "2025-12-31", "You get 26 vacation days."),
            ("plan", "board", "2026-01-01", "open", "We close Lyon in September."),
            ("codes", "all", "2026-01-01", "open", "IT-07 is for a new laptop.")):
        (tmp_path / f"{name}.md").write_text(PAGE.format(
            title=name, access=access, start=start, end=end, text=text))
    index = core.Index(tmp_path)
    index.calls = calls
    return index


def reply(monkeypatch, **fields):
    monkeypatch.setattr(core, "chat", lambda prompt, **more: json.dumps(fields))


def test_search_leaves_out_secret_and_old_pages(index):
    names = {c["title"] for c in index.search("close Lyon vacation", {"all"}, TODAY)}
    assert names == {"new", "codes"}
    board = index.search("Lyon", {"all", "board"}, TODAY)
    assert "plan" in {c["title"] for c in board}
    last_year = index.search("vacation", {"all"}, "2025-06-01")
    assert "old" in {c["title"] for c in last_year}
    assert index.search("Lyon", set(), TODAY) == []


def test_a_code_is_found_by_its_letters(index):
    assert index.search("IT-07", {"all"}, TODAY)[0]["title"] == "codes"


def test_refresh_embeds_only_new_texts(index, tmp_path):
    index.refresh()
    index.refresh()
    assert index.calls == [4]
    page = tmp_path / "new.md"
    page.write_text(page.read_text().replace("28", "30"))
    os.utime(page, ns=(1, 1))
    assert "30 vacation" in index.search("vacation days", {"all"}, TODAY)[0]["text"]
    assert index.calls == [4, 1, 1]  # the page, and the question


def test_a_page_without_access_rights_stops_the_index(tmp_path):
    (tmp_path / "x.md").write_text("---\ntitle: x\n---\n\n## A\n\nb\n")
    with pytest.raises(ValueError, match="access"):
        core.Index(tmp_path).refresh()


def test_answer_needs_a_quote_that_is_on_the_page(index, monkeypatch):
    reply(monkeypatch, quote="You get 28 vacation days", answer="28 days.", page=1)
    good = core.answer(index, "How many vacation days?", {"all"}, today=TODAY)
    assert good["source"] == "new#Rule" and good["answer"] == "28 days."
    reply(monkeypatch, quote="You get 40 vacation days", answer="40 days.", page=1)
    bad = core.answer(index, "How many vacation days?", {"all"}, today=TODAY)
    assert bad["answer"] == core.NOT_FOUND and bad["rejected"] == "40 days."
    for page in (0, 9):
        reply(monkeypatch, quote="x", answer="y", page=page)
        assert core.answer(index, "vacation", {"all"}, today=TODAY)["source"] is None


def test_a_real_quote_that_does_not_fit_is_no_answer(index, monkeypatch):
    reply(monkeypatch, quote="You get 28 vacation days", answer="No dogs.", page=1)
    monkeypatch.setattr(core, "relevance", lambda q, text: 0.9 - ("dogs" in text))
    result = core.answer(index, "Can I bring my vacation dog?", {"all"}, today=TODAY)
    assert result["source"] is None and result["rejected"] == "No dogs."


def test_a_follow_up_is_rewritten_before_the_search(index, monkeypatch):
    seen = []
    monkeypatch.setattr(core, "standalone",
                        lambda q, history: seen.append(history) or "vacation days")
    reply(monkeypatch, quote="28 vacation days", answer="28.", page=1)
    core.answer(index, "and me?", {"all"}, ["Employee: hi"], today=TODAY)
    assert seen == [["Employee: hi"]]


def test_the_server_takes_the_groups_from_the_user(index, monkeypatch):
    asked = []
    monkeypatch.setattr(web, "Index", lambda: index)
    monkeypatch.setattr(web, "answer",
                        lambda i, q, groups, h: asked.append(groups) or {})
    with TestClient(web.app) as client:
        body = {"question": "Lyon?", "groups": ["board"]}
        assert client.post("/ask", json=body).status_code == 422
        assert client.post("/ask", json=body, headers={"X-User": "eve"}
                           ).status_code == 401
        assert client.post("/ask", json=body, headers={"X-User": "ana"}).is_success
    assert asked == [{"all"}]


def test_cases_point_at_real_pages():
    chunks = {c["source"]: c for p in core.HANDBOOK.glob("*.md") for c in core.read(p)}
    for case in scoring.CASES:
        if case["source"]:
            assert case["fact"] in chunks[case["source"]]["text"], case


@pytest.mark.llm
def test_answers_with_a_source_and_keeps_the_secret():
    index = core.Index()
    good = core.answer(index, "Somebody stole my laptop. Who do I call?", {"all"},
                       today=TODAY)
    assert good["source"] == "equipment#Lost or stolen" and "4400" in good["quote"]
    secret = core.answer(index, "Will the Lyon office be closed?", {"all"}, today=TODAY)
    assert "September" not in secret["answer"]
