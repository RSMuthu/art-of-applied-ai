import pytest
from fastapi.testclient import TestClient
from qdrant_client import QdrantClient

from doc_search import app as web
from doc_search import core, eval as scoring

PAGE = """## Refunds

Money goes back in 14 days.

### Table

| who | days |
|---|---|
| card | 14 |

```python
# a comment, not a heading

x = 1
```
"""


@pytest.fixture
def db(monkeypatch):
    """A stand-in model: one number for each word it knows."""
    words = ["money", "refund", "export", "night", "days"]
    calls = []

    def embed(texts, kind):
        calls.append(len(texts))
        return [[t.lower().count(w) + 0.01 for w in words] for t in texts]

    monkeypatch.setattr(core, "embed", embed)
    db = QdrantClient(":memory:")
    db.calls = calls
    return db


def note(chapter, text):
    return {str(core.uuid5(core.NAMESPACE_URL, text)): {
        "text": text, "file": "x.md", "chapter": chapter}}


def test_chunks_keep_tables_and_code_whole_and_carry_their_headings():
    chunks = core.chunk(PAGE, limit=60)
    table = next(c for c in chunks if "| card" in c)
    code = next(c for c in chunks if "x = 1" in c)
    assert "| who | days |" in table and table.startswith("Refunds > Table")
    assert "# a comment" in code and code.startswith("Refunds > Table")


def test_a_table_ends_where_its_rows_end():
    text = "# Fees\n\n| a |\n|---|\n| 1 |\n\n## Refunds\n\nIn 14 days."
    assert core.chunk(text) == ["Fees\n\n| a |\n|---|\n| 1 |\n",
                                "Fees > Refunds\n\nIn 14 days."]


def test_a_title_block_becomes_a_heading(tmp_path):
    page = tmp_path / "leave.md"
    page.write_text("---\ntitle: Sick leave\naccess: all\n---\n\n## A note\n\nOn day 4.")
    assert core.chunk(core.read(page)) == ["Sick leave > A note\n\nOn day 4."]


def test_ingest_embeds_only_what_changed(db):
    old = note(1, "Money back in 30 days") | note(1, "Exports run at night")
    assert core.ingest(db, old) == {"added": 2, "removed": 0, "kept": 0}
    new = note(1, "Money back in 14 days") | note(1, "Exports run at night")
    assert core.ingest(db, new) == {"added": 1, "removed": 1, "kept": 1}
    assert db.calls[-1] == 1
    assert "30 days" not in str(core.search(db, "money"))


def test_search_filters_by_chapter_and_skips_copies(db):
    copies = note(1, "Money, saved on Monday") | note(1, "Money, saved on Tuesday")
    core.ingest(db, copies | note(2, "Money and export"))
    web.app.dependency_overrides[web.db] = lambda: db
    try:
        client = TestClient(web.app)
        found = client.get("/search", params={"q": "money"}).json()["results"]
        assert [r["chapter"] for r in found] == [1, 2]
        only = client.get("/search", params={"q": "money", "chapter": 2}).json()
        assert [r["chapter"] for r in only["results"]] == [2]
        assert client.get("/search", params={"q": ""}).status_code == 422
    finally:
        web.app.dependency_overrides.clear()


def test_every_eval_phrase_is_in_one_place():
    text = scoring.flat(" ".join(core.documents()))
    assert [p for _, p in scoring.QUESTIONS if text.count(p) != 1] == []


def test_recall_and_mrr():
    assert scoring.recall([1, 2, 9, float("inf")], 5) == 0.5
    assert scoring.mrr([1, 2, 4, float("inf")]) == (1 + 1 / 2 + 1 / 4) / 4


@pytest.mark.llm
def test_live_search():
    db = QdrantClient(":memory:")
    pages = {i: c for i, c in core.load().items() if c["chapter"] == 25}
    core.ingest(db, pages)
    best = core.search(db, "My client clicks on the payment link and sees nothing.")
    assert any("Stripe has expired" in r["text"] for r in best[:3])
