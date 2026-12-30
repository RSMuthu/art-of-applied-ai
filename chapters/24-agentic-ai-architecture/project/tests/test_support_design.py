"""The design is a set of documents, and these tests keep them honest."""

import re
from datetime import date
from pathlib import Path

import pytest
from support_design import core

PROJECT = Path(core.__file__).parents[1]
TRAFFIC = core.read("traffic.toml")
PRICES = core.read("prices.toml")["models"]


def test_the_bill_by_hand():
    prices = {"small": {"input": 1, "cached": 0.5, "output": 2},
              "large": {"input": 10, "cached": 5, "output": 20}}
    t = {"mails_a_day": 100, "calls_a_mail": 2, "retries": 0, "large_model_share": 0.5,
         "cached_share": 0.5, "input_tokens": 1000, "output_tokens": 100}
    # 6,000 calls; small: 750 + 200 = 950 per call, large: ten times that
    assert core.bill(t, prices) == pytest.approx(3000 * 950e-6 + 3000 * 9500e-6)


def test_the_design_stays_inside_its_walls():
    assert core.bill(core.values(TRAFFIC), PRICES) < 10_000


def test_every_assumption_has_a_source_and_a_date():
    for name, entry in TRAFFIC.items():
        assert entry["source"] in ("measured", "contract", "guess"), name
        assert entry["from"] and isinstance(entry["checked"], date), name


def test_only_guesses_are_listed_and_the_worst_comes_first():
    guesses = core.worst_guesses(TRAFFIC, PRICES)
    assert {n for n, _ in guesses} == {n for n, e in TRAFFIC.items()
                                       if e["source"] == "guess"}
    sizes = [abs(change) for _, change in guesses]
    assert sizes == sorted(sizes, reverse=True)


def test_the_budget_counts_only_what_was_judged():
    slo = {"right": {"target": 0.9, "field": "right"},
           "fast": {"target": 0.5, "field": "seconds", "at_most": 60}}
    rows = [{"right": True, "seconds": 5}] * 9 + [{"right": False, "seconds": 99}] + [
        {"right": None, "seconds": 5}] * 90
    sheet = core.budgets(rows, slo)
    assert sheet["right"]["judged"] == 10
    assert sheet["right"]["left"] == pytest.approx(0)
    assert sheet["fast"]["left"] == pytest.approx(1 - 1 / 50)


def test_the_documents_only_name_records_and_files_that_exist():
    records = {p.name[:4] for p in (PROJECT / "docs/decisions").glob("*.md")}
    for path in PROJECT.glob("docs/**/*.md"):
        text = path.read_text()
        assert set(re.findall(r"\b0\d{3}\b", text)) <= records, path
        for name in re.findall(r"`([\w.-]+\.toml)`", text):
            assert (PROJECT / name).exists(), f"{path} names {name}"


def test_a_replaced_record_and_its_successor_know_each_other():
    folder = PROJECT / "docs/decisions"
    for path in folder.glob("*.md"):
        new = re.search(r"Replaced by (\d{4})", path.read_text())
        if new:
            [successor] = folder.glob(f"{new[1]}-*.md")
            assert f"replaces {path.name[:4]}" in successor.read_text()
