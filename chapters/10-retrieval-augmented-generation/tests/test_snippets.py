import runpy
import sys
from pathlib import Path

import pytest

CODE = Path(__file__).parents[1] / "code"
SNIPPETS = sorted(CODE.glob("[0-9]*.py"))


def load(name):
    sys.path.insert(0, str(CODE))  # handbook.py and questions.py sit next to them
    try:
        return runpy.run_path(str(CODE / name))
    finally:
        sys.path.remove(str(CODE))


@pytest.mark.parametrize("path", SNIPPETS, ids=lambda p: p.stem)
def test_every_snippet_has_a_clean_capture(path):
    out = path.with_suffix(".out.txt").read_text()
    assert out.strip() and "Traceback" not in out


def test_the_handbook_hides_old_and_secret_pages():
    read = load("handbook.py")["load"]
    files = {c["file"] for c in read()}
    assert "vacation-2026" in files and "vacation-2025" not in files
    assert "plan-lyon" not in files and "salary-bands" not in files
    assert "plan-lyon" in {c["file"] for c in read(groups=None)}


def test_questions_point_at_chunks_that_have_the_fact():
    book = load("handbook.py")
    texts = {c["id"]: c["text"] for c in book["load"]() + book["parts"]()}
    for _, question, right, fact in load("questions.py")["QUESTIONS"]:
        assert fact in texts[right], question


def test_bm25_counts_rare_words_and_ignores_missing_ones():
    bm25 = load("03_hybrid.py")["bm25"]
    texts = ["the red bike", "the blue bike", "the bike KB-4417"]
    assert bm25("KB-4417", texts)[:2] == [0, 0] and bm25("KB-4417", texts)[2] > 0.5
    red, blue, _ = bm25("the red bike", texts)
    assert red > blue > 0


def test_fusion_prefers_what_is_on_both_lists():
    fuse = load("03_hybrid.py")["fuse"]
    assert fuse([1, 2, 3], [4, 2, 5])[0] == 2
    assert set(fuse([1, 2], [3, 4], top=1)) == {1, 3}


def test_the_filter_runs_before_the_search():
    m = load("09_permissions.py")
    m["find"].__globals__["embed"] = lambda texts, kind: [[1.0, 0.0]]
    import numpy as np
    chunks = [{"access": "board"}, {"access": "all"}]
    vectors = np.array([[1.0, 0.0], [0.5, 0.5]])
    assert m["find"]("x", chunks, vectors, None)[0]["access"] == "board"
    assert m["find"]("x", chunks, vectors, {"all"}) == [{"access": "all"}]


def test_rows_come_back_from_a_pdf():
    m = load("12_pdf_table.py")
    pdf = m["write_pdf"]([["Country", "Spain"], ["Lunch", ""], ["Hotel", "110"]])
    assert [t for _, _, t in m["pieces"](pdf)] == [
        "Country", "Spain", "Lunch", "Hotel", "110"]  # the empty cell left no trace
    assert m["rows"](pdf) == "| Country | Lunch | Hotel |\n| Spain | - | 110 |"


@pytest.mark.llm
def test_the_answer_names_its_page():
    m, book = load("02_rag.py"), load("handbook.py")
    chunks = [c for c in book["load"]() if c["file"] in ("equipment", "safety")]
    text = m["answer"]("Somebody stole my laptop. Which number do I call?", chunks[:5])
    assert "4400" in text and "[3]" in text
