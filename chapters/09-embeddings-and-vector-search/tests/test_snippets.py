import runpy
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

CODE = Path(__file__).parents[1] / "code"
SNIPPETS = sorted(CODE.glob("[0-9]*.py"))


def load(name):
    return runpy.run_path(str(CODE / name))


@pytest.mark.parametrize("path", SNIPPETS, ids=lambda p: p.stem)
def test_every_snippet_has_a_clean_capture(path):
    out = path.with_suffix(".out.txt").read_text()
    assert out.strip() and "Traceback" not in out


def test_cosine_measures_direction_only():
    cosine = load("01_meaning.py")["cosine"]
    a, b = np.array([1, 2, 2]), np.array([2, 2, 1])
    assert cosine(a, b) == pytest.approx(8 / 9)
    assert cosine(2 * a, b) == pytest.approx(8 / 9)


def test_exact_search_returns_the_best_in_order():
    vectors = np.eye(6)
    query = np.array([0.1, 0.9, 0.3, 0.8, 0.2, 0.0])
    assert load("02_search.py")["search"](vectors, query, k=3).tolist() == [1, 3, 2]


def test_a_blind_cut_breaks_things_and_the_other_doesnt():
    m = load("03_chunking.py")
    text = "## Fees\n\n" + "Some words here. " * 40 + "\n\n| a | b |\n|---|---|\n| 1 | 2 |\n"
    assert sum(m["damage"](m["fixed"](text, 100))) > 0
    assert m["damage"](m["chunk"](text)) == (0, 0)


def test_the_capture_shows_the_pages_of_today():
    run = subprocess.run([sys.executable, CODE / "03_chunking.py"], capture_output=True,
                         text=True, timeout=120)
    assert run.stdout == (CODE / "03_chunking.out.txt").read_text()


def test_the_walk_finds_what_exact_search_finds():
    m = load("04_graph_search.py")
    dice = np.random.default_rng(0)
    vectors = dice.standard_normal((400, 16))
    vectors /= np.linalg.norm(vectors, axis=1, keepdims=True)
    links = m["build"](vectors)
    query = vectors[7]
    found, compared = m["walk"](vectors, links, query, ef=40)
    assert found[0] == 7 and compared < 400
    truth = np.argsort(-(vectors @ query))[:5]
    assert len(set(truth) & set(found[:5])) >= 4


def test_near_copies_are_skipped():
    top = load("08_duplicates.py")["top"]
    vectors = np.array([[1, 0], [0.999, 0.04], [0.6, 0.8]])
    query = np.array([1, 0])
    assert top(vectors, query, k=2) == [0, 1]
    assert top(vectors, query, k=2, limit=0.95) == [0, 2]


@pytest.mark.llm
def test_money_back_is_closer_to_refunds_than_to_the_river():
    sys.path.insert(0, str(CODE))
    from embed import embed
    q, refund, river = embed(["How do I get my money back?", "Our refund policy",
                              "The bank of the river is muddy."], kind="clustering")
    assert q @ refund > q @ river + 0.05
