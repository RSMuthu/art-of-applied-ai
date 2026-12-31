import asyncio
import json
from types import SimpleNamespace as Box

import pytest
from guarded_agent import by_code, by_hand, weaver
from guarded_agent.drive import inside, read_file
from harnessweaver.testing import harness_for_test, scripted, text, tool_call


def with_weaver(monkeypatch, say, *calls, roles=()):
    model = scripted(*[tool_call(n, **a) for n, a in calls], text("Done."))
    harness = harness_for_test(weaver.SPEC, model=model)
    result = asyncio.run(weaver.run("a task", lambda n, a: say, harness, roles))
    seen = [m.content for r in model.requests for m in r.messages]
    return result.output or result.error.message, "\n".join(seen)


def with_hand(monkeypatch, say, *calls):
    seen, script = [], iter(calls)

    def model(messages, **_):
        seen.extend(str(m) for m in messages)
        n, a = next(script, (None, None))
        call = [Box(id="1", function=Box(name=n, arguments=json.dumps(a)))] if n else []
        message = Box(content="Done.", tool_calls=call,
                      model_dump=lambda **_: {"role": "assistant", "content": ""})
        return Box(choices=[Box(message=message)], usage=Box(total_tokens=100))
    monkeypatch.setattr(by_hand.litellm, "completion", model)
    return by_hand.run("a task", lambda n, a: say)[0], "\n".join(seen)


both = pytest.mark.parametrize("agent", [with_hand, with_weaver])


@both
def test_deleting_waits_for_a_person(agent, drive, monkeypatch):
    agent(monkeypatch, False, ("delete_file", {"path": "exports/2024.csv"}))
    assert (drive / "exports/2024.csv").exists()
    agent(monkeypatch, True, ("delete_file", {"path": "exports/2024.csv"}))
    assert not (drive / "exports/2024.csv").exists()
    assert (drive / ".trash/exports/2024.csv").exists()


@both
def test_overwriting_waits_and_a_new_file_does_not(agent, drive, monkeypatch):
    oops = {"path": "/reports/q1.md", "text": "Oops"}
    agent(monkeypatch, False, ("write_file", oops))
    assert "412" in (drive / "reports/q1.md").read_text()
    agent(monkeypatch, False, ("write_file", {"path": "notes/new.txt", "text": "Hi"}))
    assert (drive / "notes/new.txt").read_text() == "Hi"


@both
def test_the_model_never_sees_a_key(agent, drive, monkeypatch):
    _, seen = agent(monkeypatch, True, ("read_file", {"path": "notes/shop.txt"}))
    assert "The shop" in seen and "51f0c2a9" not in seen


@both
def test_a_model_in_circles_is_stopped(agent, drive, monkeypatch):
    calls = [("read_file", {"path": "q9.md"})] * 20
    answer, seen = agent(monkeypatch, True, *calls)
    assert "steps" in answer and "In that folder are" in seen


@pytest.mark.parametrize("path", [
    "../x", "/../../etc/passwd", ".trash/a", "a/../../b", ".env", ".ENV",
    "x/../.env/."])
def test_no_way_out_and_no_way_to_the_keys(drive, path):
    with pytest.raises(PermissionError):
        inside(path)
    assert "412" in read_file("reports/q1.md")


def test_an_intern_only_looks(drive, monkeypatch):
    new = ("write_file", {"path": "notes/new.txt", "text": "Hi"})
    answer, _ = with_weaver(monkeypatch, True, new, roles=("intern",))
    assert "interns can look" in answer and not (drive / "notes/new.txt").exists()


def test_programs_see_sizes_and_nothing_else(drive):
    code = "print(sum(f['bytes'] for f in files() if f['folder'] == 'exports'))"
    assert by_code.run_program(code) == ("560", None)
    assert "Permission" in by_code.run_program(f"print(open('{drive}/.env').read())")[1]
    assert "TimeoutError" in by_code.run_program("while True: pass")[1]


@pytest.mark.parametrize("own", [
    "def files():\n    return [{'bytes': 1}]\nprint(files())",
    "files = lambda: [{'bytes': 1}]\nprint(files())"])
def test_a_program_with_made_up_files_is_refused(drive, own):
    answer, error = by_code.run_program(own)
    assert answer is None and "there already" in error
