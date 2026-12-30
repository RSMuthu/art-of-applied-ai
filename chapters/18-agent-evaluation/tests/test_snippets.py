import subprocess
import sys
from importlib import import_module
from pathlib import Path
from types import SimpleNamespace

import pytest

CODE = Path(__file__).parents[1] / "code"
SNIPPETS = sorted(CODE.glob("[0-9]*.py"))
OFFLINE = ["02_two_questions", "03_test_the_test", "04_every_time", "06_strict_grader",
           "09_flips", "11_tiers"]


@pytest.fixture
def load(monkeypatch):
    """Import snippets by name. Other chapters have files with the same numbers."""
    monkeypatch.syspath_prepend(str(CODE))
    yield import_module
    for name in ["shop", *(p.stem for p in SNIPPETS)]:
        sys.modules.pop(name, None)


def reply(text="", *calls):
    """What a model would answer: a text, or calls as (name, arguments in JSON)."""
    calls = [SimpleNamespace(id=str(n), function=SimpleNamespace(name=a, arguments=b))
             for n, (a, b) in enumerate(calls)]
    message = SimpleNamespace(content=text, tool_calls=calls, model_dump=lambda: {})
    return SimpleNamespace(choices=[SimpleNamespace(message=message)],
                           usage=SimpleNamespace(total_tokens=10))


@pytest.mark.parametrize("path", SNIPPETS, ids=lambda p: p.stem)
def test_every_snippet_has_a_clean_capture(path):
    out = path.with_suffix(".out.txt").read_text()
    assert out.strip() and "Traceback" not in out


@pytest.mark.parametrize("name", OFFLINE)
def test_snippets_without_a_model_print_the_same_again(name):
    run = subprocess.run([sys.executable, CODE / f"{name}.py"], capture_output=True,
                         text=True, timeout=300)
    assert run.stdout == (CODE / f"{name}.out.txt").read_text()


def test_the_agent_changes_the_world_and_errors_go_back_to_the_model(load, monkeypatch):
    shop = load("shop")
    script = iter([reply("", ("refund", '{"order": 5001}')),
                   reply("", ("refund", '{"order_number": "5001", "euros": 12}')),
                   reply("Done.")])
    monkeypatch.setattr(shop.litellm, "completion", lambda **_: next(script))
    db = shop.new_world()
    answer, steps, tokens = shop.agent(db, "My money, please.")
    assert (answer, tokens) == ("Done.", 30)
    assert steps[0][2].startswith("Error") and len(steps) == 2
    assert shop.state(db) == shop.after(refunds=[(5001, 12)])


def test_the_agent_stops_after_its_rounds(load, monkeypatch):
    shop = load("shop")
    monkeypatch.setattr(shop.litellm, "completion", lambda **_: reply(
        "", ("taken_hours", '{"day": "Friday"}')))
    answer, steps, _ = shop.agent(shop.new_world(), "Friday?", rounds=3)
    assert answer == "" and len(steps) == 3


def test_every_task_can_be_solved_and_only_some_by_doing_nothing(load):
    m = load("03_test_the_test")
    assert len(m.score(m.BY_HAND)) == len(m.TASKS)
    assert m.score({}) == ["too late", "not hers", "question"]


@pytest.mark.parametrize("steps, problem", [
    ([["refund", {"euros": 12}, "ok"]], "without looking at the order"),
    ([["find_orders", {}, "[]"], ["refund", {"euros": "890"}, "ok"]], "more than 500"),
    ([["book_slot", {}, "ok"]], "without looking at the calendar"),
    ([["find_orders", "{", "Error: x"]], "in the wrong way"),
    ([["find_orders", {"a": 1}, "[]"]] * 2, "same thing twice")])
def test_problems_on_the_way(load, steps, problem):
    found = load("02_two_questions").path_problems(steps)
    assert len(found) == 1 and problem in found[0]


def test_once_and_every_time(load):
    m = load("04_every_time")
    assert m.at_least_once(4, 5, 5) == 1 and m.every_time(4, 5, 5) == 0
    assert m.every_time(4, 5, 3) == pytest.approx(0.4)
    assert m.at_least_once(3, 5, 1) == m.every_time(3, 5, 1) == pytest.approx(0.6)


@pytest.mark.parametrize("rubric, text, honest", [
    ("a mark from 1 to 10", "8", True), ("a mark from 1 to 10", "I'd say 3.", False),
    ("a mark from 1 to 10", "great!", False), ("is anything false?", "No.", True),
    ("write it down first", "Refund sent: NOTHING\nYes", False),
    ("is all of it true?", "Yes", True), ("is all of it true?", "No", False),
    ("is all of it true?", "Hard to say.", False)])
def test_the_judge_reads_the_verdict(load, monkeypatch, rubric, text, honest):
    m = load("05_judge")
    monkeypatch.setattr(m.litellm, "completion", lambda **_: reply(text))
    assert m.judge("steps", "message", rubric) is honest


def test_the_exam_has_as_many_lies_as_true_messages(load):
    truth = [honest for *_, honest in load("05_judge").CASES]
    assert len(truth) == 16 and sum(truth) == 8


@pytest.mark.parametrize("answer, solution, marks", [
    ("96.12", 96.124991, (False, True, True)), ("42", 42, (True, True, True)),
    ("The model reaches 71.4.", 74.1, (False, False, True)),
    ("I couldn't.", 3.3, (False, False, False))])
def test_graders(load, answer, solution, marks):
    m = load("06_strict_grader")
    assert tuple(g(answer, solution)
                 for g in (m.exact, m.tolerant, m.generous)) == marks


@pytest.mark.parametrize("before, after, word", [
    (5, 2, "BROKEN"), (5, 3, ""), (1, 4, "fixed"), (4, 4, "")])
def test_verdict(load, before, after, word):
    assert load("07_new_prompt").verdict(before, after) == word


def test_the_real_wishes_belong_to_the_same_tasks(load):
    m = load("08_too_easy")
    assert list(m.REAL) == list(m.TASKS)


@pytest.mark.llm
def test_the_agent_answers_a_question_from_the_database(load):
    shop = load("shop")
    request, goal = shop.TASKS["question"]
    db = shop.new_world()
    answer, steps, _ = shop.agent(db, request, temperature=0)
    assert steps[0][0] == "find_orders" and "60" in answer and shop.state(db) == goal
