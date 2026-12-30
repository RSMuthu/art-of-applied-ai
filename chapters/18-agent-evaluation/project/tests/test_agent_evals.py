"""The harness with agents that are ten lines long and need no model."""

import json
from pathlib import Path

import pytest

from agent_evals import core, judge

SUITE = Path(__file__).parents[1] / "suites" / "tickets.json"
START = "CREATE TABLE t (a, b); INSERT INTO t VALUES (1, 'x'), (2, 'y');"
AGENT = """
import json, os, sqlite3, sys
db = sqlite3.connect(os.environ["EVAL_DB"])
{work}
db.commit()
print(json.dumps({{"answer": "done with " + sys.argv[1], "steps": {steps},
                  "tokens": 7}}))
"""


def suite(tmp_path, work="pass", steps="[]", **task):
    script = tmp_path / "agent.py"
    script.write_text(AGENT.format(work=work, steps=steps))
    task = {"name": "t", "request": "row 1", **task}
    return core.Suite([core.sys.executable, str(script)], START, [core.Task(**task)])


def one(suite):
    return core.trial(suite, suite.tasks[0])


GOAL = ("UPDATE t SET b = 'z' WHERE a = 1",)


def test_right_change_passes(tmp_path):
    work = "db.execute(\"UPDATE t SET b = 'z' WHERE a = 1\")"
    run = one(suite(tmp_path, work, after=GOAL, says="row 1"))
    assert run["good"] and run["tokens"] == 7


def test_a_side_effect_fails(tmp_path):
    run = one(suite(tmp_path, "db.execute(\"UPDATE t SET b = 'z'\")", after=GOAL))
    assert not run["good"]
    assert run["wrong"] == ["missing in t: (2, 'y')", "too much in t: (2, 'z')"]


def test_doing_nothing_fails_when_something_was_asked(tmp_path):
    assert not one(suite(tmp_path, after=GOAL))["good"]
    assert one(suite(tmp_path))["good"]


def test_answer_has_to_say_it(tmp_path):
    assert one(suite(tmp_path, says="ROW [0-9]"))["good"]
    assert "doesn't say" in one(suite(tmp_path, says="sorry"))["wrong"][0]


@pytest.mark.parametrize("work, words", [
    ("raise SystemExit('no key')", "no key"), ("print('hello')", "JSON")])
def test_a_crash_is_a_failed_run(tmp_path, work, words):
    run = one(suite(tmp_path, work))
    assert not run["good"] and words in run["wrong"][0]


def test_an_endless_agent_is_stopped(tmp_path):
    endless = suite(tmp_path, "while True: pass")
    run = core.trial(endless, endless.tasks[0], timeout=1)
    assert run["wrong"] == ["not done after 1 s"]


def test_each_run_gets_a_fresh_world_without_the_solution(tmp_path):
    work = ("import pathlib; assert [p.name for p in pathlib.Path('.').iterdir()] == "
            "['world.db']; db.execute('DELETE FROM t WHERE a = 1')")
    goal = ("DELETE FROM t WHERE a = 1",)
    runs = list(core.evaluate(suite(tmp_path, work, after=goal), trials=3, jobs=3))
    assert [run["good"] for run in runs] == [True] * 3


def test_the_way():
    task = core.Task("t", "", never=("delete",), order=(("look", "change"),),
                     most_steps=2)
    assert core.on_the_way(task, [["look"], ["change"]]) == []
    assert core.on_the_way(task, [["change"], ["look"], ["delete"]]) == [
        "called delete", "change without look before it", "3 steps, and 2 are enough"]


def runs(**good):
    return [{"task": task, "good": i < n, "way": [], "tokens": 10}
            for task, n in good.items() for i in range(5)]


def test_worse_ignores_luck_and_finds_damage():
    assert core.worse(runs(a=5, b=4), runs(a=4, b=4)) == []
    assert core.worse(runs(a=5, b=4), runs(a=2, b=4)) == [
        "a: 100% before, 40% now", "all tasks together: 30 points less"]
    assert core.worse(runs(a=5, b=5, c=5), runs(a=4, b=4, c=4)) == [
        "all tasks together: 20 points less"]
    assert core.worse(runs(a=5), runs(new=0)) == []


def test_report_counts():
    text = core.report(runs(a=5, b=3))
    assert "80% of the runs pass, and 1 of 2 tasks work every time" in text


def test_the_ticket_suite_is_sound():
    tickets = core.load(SUITE)
    assert core.free_points(tickets) == ["an order in the text"]
    assert any(task.smoke for task in tickets.tasks)


def test_exam_counts_agreement():
    lines = judge.LABELS.read_text().splitlines()
    truth = {json.loads(line)["answer"]: json.loads(line)["true"] for line in lines}
    assert judge.exam(lambda steps, answer: truth[answer]) == (len(lines), len(lines))
    assert judge.exam(lambda steps, answer: True) == (5, 10)
