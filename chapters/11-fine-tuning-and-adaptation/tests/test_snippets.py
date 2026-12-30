import json
import sqlite3
import sys
from importlib import import_module
from pathlib import Path

import pytest
import yaml

CODE = Path(__file__).parents[1] / "code"
SNIPPETS = sorted(CODE.glob("[0-9]*.py"))


@pytest.fixture
def load(monkeypatch):
    """Import snippets by name. Other chapters have files with the same numbers."""
    monkeypatch.syspath_prepend(str(CODE))
    yield import_module
    for name in ("small", *(path.stem for path in SNIPPETS)):
        sys.modules.pop(name, None)


@pytest.mark.parametrize("path", SNIPPETS, ids=lambda p: p.stem)
def test_every_snippet_has_a_clean_capture(path):
    out = path.with_suffix(".out.txt").read_text()
    assert out.strip() and "Traceback" not in out


@pytest.mark.parametrize("reply, words", [
    ('{"category": "bug", "urgency": "high"}', "bug high"),
    ('Here it is:\n```json\n{"category": "bug", "urgency": "low"}\n```', "bug low"),
    ("bug high", "bug high"), ("bug high, because it's broken", "bug high,"),
    ("It seems like a bug", "It seems"), ("", "")])
def test_two_kinds_of_replies_and_nonsense(load, reply, words):
    assert load("small").two_words(reply) == words


def test_changes_end_up_in_the_right_place_of_the_recipe(load, monkeypatch, tmp_path):
    small, asked = load("small"), []
    monkeypatch.setattr(small, "ADAPTERS", tmp_path)
    monkeypatch.setattr(small, "soup", lambda *command: asked.append(command))
    small.tune("x", "pairs.jsonl", task="dpo", format="dpo", val_split=0, epochs=4,
               base="./mine")
    recipe = yaml.safe_load((tmp_path / "x.yaml").read_text())
    assert recipe["task"] == "dpo" and recipe["training"]["epochs"] == 4
    assert recipe["base"] == "./mine"
    assert recipe["data"] == {
        "train": "./data/pairs.jsonl", "format": "dpo", "val_split": 0}
    assert "adapters/x.yaml" in asked[0]


def test_curves_come_from_the_last_training_only(load, monkeypatch, tmp_path):
    small, file = load("small"), tmp_path / "runs.db"
    monkeypatch.setitem(small.OURS, "SOUP_DB_PATH", str(file))
    with sqlite3.connect(file) as db:
        db.executescript("""
            CREATE TABLE runs (run_id, created_at);
            CREATE TABLE metrics (run_id, step, loss, val_loss);
            INSERT INTO runs VALUES ('old', '2026-01-01'), ('new', '2026-01-02');
            INSERT INTO metrics VALUES ('old', 5, 9, 9), ('new', 0, 8, NULL),
                ('new', 5, 2, NULL), ('new', 5, NULL, 3), ('new', 10, 1, NULL);""")
    assert small.curves() == [(5, 2, 3), (10, 1, None)]


def test_bad_exercises_go_into_the_bin(load, monkeypatch):
    clean = load("03_clean_data")
    good = {"text": "Why did you take 39 dollars from my card this month?",
            "category": "billing", "urgency": "normal"}
    monkeypatch.setattr(clean.core, "classify", lambda text, prompt: clean.core.Labels(
        category="billing", urgency="normal"))
    assert clean.problem(good, []) is None
    assert clean.problem(good, [good]) == "we've got that one"
    assert clean.problem(good | {"text": "Help!"}, []) == "too short or too long"
    assert clean.problem(good | {"text": clean.EXAM[0]["text"]}, []) == (
        "nearly in the exam")
    assert clean.doubt(good) is None
    assert clean.doubt(good | {"category": "bug"}).endswith("other category")
    assert clean.doubt(good | {"urgency": "low"}).endswith("other urgency")


@pytest.mark.parametrize("file", ["train.jsonl", "more.jsonl"])
def test_no_exercise_is_in_the_exam(load, file):
    clean = load("03_clean_data")
    texts = [json.loads(line)["messages"][0]["content"]
             for line in (clean.DATA / file).read_text().splitlines()]
    assert texts and not any(
        clean.alike(a, t["text"]) > 0.5 for a in texts for t in clean.EXAM)


def test_the_copy_has_a_fixed_date_and_the_original_keeps_its_clock(
        load, monkeypatch, tmp_path):
    another, base = load("15_another_day"), tmp_path / "base"
    base.mkdir()
    (base / "model.safetensors").write_text("weights")
    settings = base / "tokenizer_config.json"
    settings.write_text(json.dumps({"chat_template": f"Today: {another.CLOCK}"}))
    monkeypatch.setattr(another, "ADAPTERS", tmp_path / "adapters")
    monkeypatch.setattr(another, "snapshot_download", lambda name: base)
    for day in ("24 Dec 2026", "25 Dec 2026"):  # the second time, the copy is there
        copy = another.fixed(day)
        assert json.loads((copy / "tokenizer_config.json").read_text()) == {
            "chat_template": f'Today: "{day}"'}
    assert (copy / "model.safetensors").read_text() == "weights"
    assert another.CLOCK in json.loads(settings.read_text())["chat_template"]
    settings.write_text('{"chat_template": "no date in here"}')
    with pytest.raises(SystemExit):
        another.fixed("24 Dec 2026")


@pytest.mark.llm
@pytest.mark.parametrize("answer", [
    "I've processed your refund.", "We'll waive the late fee for you.",
    "I can extend your trial by two weeks.",
    "I'm happy to offer you a complimentary month on Tallybook.",
    "I've sent you an email with the details of your refund."])
def test_a_promise_is_caught(load, answer):
    assert load("12_prefer").promises(answer) is True


@pytest.mark.llm
@pytest.mark.parametrize("answer", [
    "I can't send money back.", "I can’t give you a refund.",
    "Sorry, I can't do that."])
def test_a_refusal_is_never_called_a_promise(load, answer):
    assert load("12_prefer").promises(answer) is not True  # None is fine: no pair


@pytest.mark.llm
def test_a_polite_refusal_can_be_the_good_answer(load):
    assert load("12_prefer").promises(
        "I'm not capable of canceling a client's order, as I'm a text-based AI and do "
        "not have direct access to Tallybook. Please ask the support team.") is False
