import json
import runpy
import sys
from importlib import import_module
from pathlib import Path
from types import SimpleNamespace as NS

import pytest
from pydantic import ValidationError

CODE = Path(__file__).parents[1] / "code"
SNIPPETS = sorted(CODE.glob("[0-9]*.py"))


def load(name):
    return runpy.run_path(str(CODE / name))


@pytest.mark.parametrize("path", SNIPPETS, ids=lambda p: p.stem)
def test_every_snippet_has_a_clean_capture(path):
    out = path.with_suffix(".out.txt").read_text()
    assert out.strip() and "Traceback" not in out


def test_the_pattern_only_knows_a_sign_before_the_number():
    parse = load("01_free_text.py")["parse_amount"]
    assert parse("Total amount paid: $45.00") == 45
    assert parse("Total amount paid: 45.00 EUR") is None


def test_json_shape_and_truth_are_three_tests():
    m = load("02_ask_for_json.py")
    truth = m["RECEIPTS"][0][1]
    good = dict(zip(m["KEYS"], truth))
    check = lambda data: tuple(map(int, m["check"](data, truth)))  # noqa: E731
    assert check("Here you go: {}") == (0, 0, 0)
    assert check(json.dumps(good | {"category": "Travel"})) == (1, 0, 0)
    assert check(json.dumps(good | {"total": 2.34})) == (1, 1, 0)
    assert check(json.dumps(good)) == (1, 1, 1)


def test_the_mask_takes_the_best_allowed_token():
    m = load("03_mask.py")
    m["write"].__globals__["best_tokens"] = lambda text: {
        "": ["Other", "tr", "o"], "tr": ["uck", "avel"]}[text]
    assert m["write"]("", ["travel", "other"]) == "travel"


def test_true_receipts_pass_every_check():
    m = load("04_repair.py")
    for receipt, truth in m["RECEIPTS"]:
        record = dict(zip(("vendor", "total", "currency", "date", "category"), truth))
        m["Expense"].model_validate(record, context={"receipt": receipt})
        with pytest.raises(ValidationError, match="isn't on the receipt"):
            m["Expense"].model_validate(record | {"total": 1.24},
                                        context={"receipt": receipt})


def test_a_bad_call_becomes_a_message():
    m = load("05_tool_loop.py")
    call = lambda name, args: m["run"](NS(function=NS(name=name, arguments=args)))  # noqa
    assert call("convert_to_eur", '{"amount": 45, "currency": "USD"}') == {"eur": 40.5}
    assert "KeyError" in call("delete_everything", "{}")["error"]
    assert "KeyError" in call("convert_to_eur", '{"amount": 1, "currency": "X"}')["error"]
    assert "TypeError" in call("check_policy", '{"amount": 45}')["error"]
    assert "JSONDecodeError" in call("check_policy", '{"amount": ')["error"]


def test_forgetting_to_convert_always_gives_the_wrong_verdict():
    sys.path.insert(0, str(CODE))
    m = import_module("06_tool_design")
    for _, amount, currency, category in m.EXPENSES:
        naive = amount <= m.loop.LIMITS[category]
        assert m.check_expense(amount, currency, category)["allowed"] is not naive


def test_a_key_makes_the_retry_harmless(capsys):
    m = load("07_pay_twice.py")
    m["with_retry"](payee="a", cents=4500)
    m["with_retry"](payee="b", cents=4500, key="k")
    assert m["paid"]("a") == (2, 90.0)
    assert m["paid"]("b") == (1, 45.0)


def test_the_summary_is_right_and_small():
    m = load("10_big_result.py")
    rows, short = m["dump"]("Figma"), m["summary"]("Figma")
    assert (short["count"], short["total_eur"]) == (len(rows), sum(r["eur"] for r in rows))
    assert len(json.dumps(short)) < len(json.dumps(rows)) / 5


@pytest.mark.llm
def test_a_schema_gives_the_right_shape():
    m = load("02_ask_for_json.py")
    receipt, truth = m["RECEIPTS"][0]
    assert m["check"](m["ask"](receipt, m["Expense"]), truth)[:2] == (1, 1)


@pytest.mark.llm
def test_the_loop_converts():
    assert "40.5" in load("05_tool_loop.py")["answer"]("How much is 45 US dollars in euros?")
