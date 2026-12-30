import re
import runpy
import sys
from pathlib import Path

import numpy as np
import pytest

CODE = Path(__file__).resolve().parent.parent / "code"


@pytest.fixture(autouse=True)
def import_from_code(monkeypatch):
    monkeypatch.syspath_prepend(str(CODE))  # snippets import invoices.py beside them
    yield
    sys.modules.pop("invoices", None)


def run(name):
    return runpy.run_path(str(CODE / name), run_name="snippet")


@pytest.mark.parametrize("snippet", sorted(p.name for p in CODE.glob("[0-9]*.py")))
def test_every_snippet_has_a_clean_capture(snippet):
    out = CODE / snippet.replace(".py", ".out.txt")  # written by `make outputs CH=02`
    text = out.read_text()
    assert text.strip() and "Traceback" not in text


def test_gradient_descent_lands_on_the_exact_line(capsys):
    run("01_fit_a_line.py")
    lines = re.findall(r"days = +(\S+) \+ +(\S+) x share", capsys.readouterr().out)
    assert lines[-1] == lines[-2]  # the exact answer, then the last training step


def test_probabilities_rise_with_the_share_that_was_late(capsys):
    run("02_logistic.py")
    late = [int(n) for n in re.findall(r"(\d+)% were late", capsys.readouterr().out)]
    assert len(late) == 5 and late == sorted(late)


def test_tree_finds_the_split_a_person_would():
    grow = run("03_tree_from_scratch.py")["grow"]
    x = np.array([[1.0, 5.0], [2.0, 1.0], [8.0, 4.0], [9.0, 2.0]])
    feature, cut, below, above = grow(x, np.array([0, 0, 1, 1]), depth=1)
    assert feature == 0 and 2 <= cut < 8 and (below, above) == (0, 1)


def test_deep_tree_memorizes_and_boosting_does_not(capsys):
    run("03_tree_from_scratch.py")
    out = capsys.readouterr().out
    seen, new = map(int, re.search(r"depth 12 +(\d+)% +(\d+)%", out).groups())
    boosted = int(re.search(r"60 trees +\d+% +(\d+)%", out)[1])
    assert seen - new > 15 and boosted > new


def test_kmeans_separates_three_obvious_groups():
    best_of = run("04_kmeans.py")["best_of"]
    rng = np.random.default_rng(0)
    truth = np.repeat([0, 1, 2], 30)
    x = np.array([[0, 0], [10, 0], [0, 10]])[truth] + rng.normal(size=(90, 2))
    group, _ = best_of(x, 3)
    assert len(set(zip(truth, group))) == 3  # each true group maps to one found group


def test_squeeze_keeps_everything_when_nothing_is_dropped():
    snippet = run("05_ticket_map.py")
    x = np.random.default_rng(0).normal(size=(12, 4)) * [9, 3, 1, 0.1]
    kept = [snippet["squeeze"](x, k)[1] for k in (1, 2, 4)]
    assert kept == sorted(kept) and kept[0] > 0.6 and kept[-1] == pytest.approx(1)
    near = snippet["neighbor_agrees"](np.array([[0.0], [0.1], [5.0], [5.1]]),
                                      np.array(["a", "a", "b", "a"]))
    assert near == 0.5  # the last two disagree with each other


def test_best_threshold_is_near_the_price_ratio():
    snippet = run("07_threshold.py")
    fresh = snippet["test"]
    cost = {t: snippet["score"](fresh, t)["cost"] for t in (0.24, 0.5, 0.9)}
    assert cost[0.24] < cost[0.5] < cost[0.9]


def test_leaked_column_collapses_live(capsys):
    run("08_leakage.py")
    out = capsys.readouterr().out
    offline, live, honest = map(int, re.findall(r"(\d+)% right", out))
    assert offline >= 98 and live < 65 and live < honest < offline


def test_never_flagging_scores_as_well_as_the_plain_model(capsys):
    run("09_rare_class.py")
    rows = re.findall(r"([\d.]+)% +(\d+) +(\d+) +(\d+)$", capsys.readouterr().out, re.M)
    never, plain, lower, weighted = [(float(r), int(found)) for r, found, _, _ in rows]
    assert never[0] >= plain[0] - 0.5 and plain[1] < 40
    assert lower[1] > 90 and weighted[1] > 90


def test_shared_features_give_the_offline_answers(capsys):
    snippet = run("10_skew.py")
    assert snippet["live"].mean() == 1  # cents read as dollars: everything is late
    assert (snippet["fixed"] == snippet["offline"]).all()


def test_drift_alert_fires_before_accuracy_falls(capsys):
    psi = run("11_drift.py")["psi"]
    rows = [r.split() for r in capsys.readouterr().out.splitlines()[2:]]
    right = [int(r[2].rstrip("%")) for r in rows]
    first_alert = next(i for i, r in enumerate(rows) if r[-1] == "alert")
    assert right[first_alert] >= right[0] and right[-1] < right[0] - 5
    x = np.random.default_rng(0).normal(size=5000)
    assert psi(x, x) == 0 and psi(x, x + 1) > 0.25
