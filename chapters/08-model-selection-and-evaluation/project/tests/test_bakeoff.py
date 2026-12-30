import json

import numpy as np
import pytest
from fastapi.testclient import TestClient

from bakeoff import app as web
from bakeoff import chart, core


def case(check, answer, labels=()):
    return core.Case(group="g", prompt="p", check=check, answer=answer, labels=labels)


@pytest.mark.parametrize("item, reply, ok", [
    (case("label", "bug", ["bug", "billing"]), "Bug.", True),
    (case("label", "bug", ["bug", "billing"]), "A bug, not billing", False),
    (case("label", "bug", ["bug", "billing"]), "debugging", False),
    (case("number", 1240), "Paid: 1.240,00 EUR", True),
    (case("number", 203.35), "142 + 61.35 = 203.35", True),
    (case("number", 7), "on 12.05.2026", False),
    (case("number", 7), "no idea", False),
    (case("contains", "Pro"), "You need the pro plan.", True)])
def test_checks(item, reply, ok):
    assert core.passes(item, reply) is ok


def test_the_cases_that_come_with_it_are_valid():
    cases = core.load()
    assert len(cases) == 30 and len({c.prompt for c in cases}) == 30
    assert all(c.answer in c.labels for c in cases if c.check == "label")


def test_frontier_keeps_what_nobody_beats():
    points = [("small", .8, 1), ("slow", .8, 3), ("large", .9, 9), ("worse", .7, 2)]
    assert [p[0] for p in core.frontier(points)] == ["small", "large"]


def result(oks, digest="a"):
    return {"model": "m", "digest": digest, "rows": [
        {"prompt": f"case {i}", "ok": ok, "seconds": 1.0} for i, ok in enumerate(oks)]}


def test_the_gate_looks_at_cases_and_not_at_the_total(capsys):
    before, after = result([1, 1, 0, 0]), result([1, 0, 1, 0], digest="b")
    assert core.gate(before, after) == 1  # the same score, and case 1 broke
    printed = capsys.readouterr().out
    assert "a -> b" in printed and "case 1" in printed
    assert core.gate(before, after, allowed=1) == 0


def test_the_gate_refuses_a_different_eval_set():
    with pytest.raises(ValueError, match="new baseline"):
        core.gate(result([1, 1]), result([1, 1, 1]))


def test_run_and_gate_from_the_command_line(monkeypatch, tmp_path):
    monkeypatch.setattr(core, "RESULTS", tmp_path)
    monkeypatch.setattr(core, "digest", lambda model: "a")
    answers = {c.prompt: str(c.answer) for c in core.load()}
    monkeypatch.setattr(core, "ask", lambda model, p: (answers.get(p, ""), 3))
    assert not core.main(["run", "x/y:1"])
    assert core.main(["gate", "x/y:1"]) == 0
    monkeypatch.setattr(core, "ask", lambda model, p: ("0", 1))
    assert core.main(["gate", "x/y:1"]) == 1


def test_chart_is_drawn(tmp_path):
    chart.draw([("a/small", .8, 1), ("a/large", .9, 9)], tmp_path / "f.svg")
    assert "<svg" in (tmp_path / "f.svg").read_text()


def test_the_router_sends_hard_and_new_requests_up(monkeypatch, tmp_path):
    space = {"label": [1, 0, 0], "sum": [0, 1, 0]}
    monkeypatch.setattr(web, "embed", lambda texts: np.array(
        [space.get(t.split()[0], [0, 0, 1]) for t in texts], float))
    monkeypatch.setattr(web, "path", lambda model: tmp_path / "small.json")
    rows = [{"prompt": f"label {i}", "ok": True} for i in range(3)]
    rows += [{"prompt": f"sum {i}", "ok": i > 0} for i in range(3)]
    (tmp_path / "small.json").write_text(json.dumps({"rows": rows}))
    monkeypatch.setattr(web, "ask", lambda model, prompt: ("ok", 1))
    with TestClient(web.app) as client:
        used = [client.post("/ask", json={"prompt": p}).json()["model"]
                for p in ("label me", "sum these", "a poem please")]
        assert used == [web.SMALL, web.LARGE, web.LARGE]
        assert client.post("/ask", json={"prompt": ""}).status_code == 422


@pytest.mark.llm
def test_a_real_model_passes_most_easy_cases():
    cases = [c for c in core.load() if c.group == "easy"][:4]
    assert core.summary(core.run(core.MODELS[0], cases))[1] >= 0.75
