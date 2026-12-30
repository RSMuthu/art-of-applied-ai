import json
import sys
from importlib import import_module
from pathlib import Path
from types import SimpleNamespace as Box

import pytest

CODE = Path(__file__).parents[1] / "code"
SNIPPETS = sorted(CODE.glob("[0-9]*.py"))


@pytest.fixture
def load(monkeypatch):
    """Import snippets by name. Other chapters have files with the same numbers."""
    monkeypatch.syspath_prepend(str(CODE))
    yield import_module
    for name in ["drive", *(p.stem for p in SNIPPETS)]:
        sys.modules.pop(name, None)


@pytest.mark.parametrize("path", SNIPPETS, ids=lambda p: p.stem)
def test_every_snippet_has_a_clean_capture(path):
    out = path.with_suffix(".out.txt").read_text()
    assert out.strip() and "Traceback" not in out


def replies(*calls):
    """A model that makes these calls, one after the other, and then says Done."""
    script = iter(calls)

    def completion(messages, **_):
        name, arguments = next(script, (None, None))
        call = [Box(id="1", function=Box(name=name, arguments=json.dumps(arguments)))]
        message = Box(content="Done.", tool_calls=call if name else [],
                      model_dump=lambda **_: {"role": "assistant", "content": ""})
        return Box(choices=[Box(message=message)], usage=Box(total_tokens=1000))
    return completion


def test_the_loop_has_three_exits(load, tmp_path, monkeypatch):
    m = load("02_harness")
    tools = load("drive").tools(load("drive").make(tmp_path))
    look = ("read_file", {"path": "notes/todo.txt"})
    monkeypatch.setattr(m.litellm, "completion", replies(look))
    assert m.agent("x", tools)[0] == "Done."
    monkeypatch.setattr(m.litellm, "completion", replies(*[look] * 50))
    assert "too many steps" in m.agent("x", tools)[0]
    assert "token budget" in m.agent("x", tools, tokens=2500)[0]


def test_mistakes_become_messages(load, tmp_path):
    run_tool = load("02_harness").run_tool
    tools = load("drive").tools(load("drive").make(tmp_path))
    assert "2026-q1.md" in run_tool(tools, "read_file", '{"path": "reports/q1.md"}')
    for name, arguments in (("no_such_tool", "{}"), ("read_file", "{broken"),
                            ("read_file", '{"file": "x"}'),
                            ("read_file", '{"path": "../../etc/passwd"}')):
        assert run_tool(tools, name, arguments).startswith("Error: ")


@pytest.mark.parametrize("path", [".env", "/.env", ".ENV", "x/../.env", ".env/."])
def test_the_lock_looks_at_the_real_file(load, tmp_path, path):
    m, drive = load("03_permissions"), load("drive")
    tools = m.guarded(drive.tools(drive.make(tmp_path)), lambda *_: True, tmp_path)
    with pytest.raises(PermissionError):
        tools["read_file"](path=path)


def test_an_unsorted_tool_needs_a_person(load, tmp_path):
    guarded = load("03_permissions").guarded
    tools = guarded({"pay": lambda euros: "paid"}, lambda *_: False, tmp_path)
    with pytest.raises(PermissionError):
        tools["pay"](euros=5)


def test_nothing_gets_out_of_the_sandbox(load):
    m = load("04_escapes")
    with m.Monty() as pool:
        results = [m.run(pool, code, {"size": lambda n: 21}) for code in m.PROGRAMS]
    assert results[0] == "42"
    assert all("Error" in r for r in results[1:])


def test_programs_get_the_right_numbers(load):
    m = load("05_code_mode")
    code = "print(sum(file_info(p)['mb'] for p in list_paths('exports')))"
    assert m.run(code) == (m.QUESTIONS[0][1], None)
    assert "NameError" in m.run("print(nothing)")[1]


def test_hooks_run_in_order(load, tmp_path):
    m, drive = load("06_hooks"), load("drive")
    tools, lines = drive.tools(drive.make(tmp_path)), []
    rules = {"before": [m.not_twice()], "after": [m.no_secrets, m.log(lines)]}
    shown = [m.hooked(tools, "read_file", '{"path": ".env"}', **rules) for _ in range(3)]
    assert "kes-live" not in "".join(shown + lines)
    assert "exactly this twice" in shown[2] and len(lines) == 2


@pytest.mark.parametrize("path", ["", ".", "/", "..", "exports/../.."])
def test_the_whole_drive_stays(load, tmp_path, path):
    m = load("08_wrong_folder")
    root = m.drive(tmp_path)
    with pytest.raises(PermissionError):
        m.to_trash(root, path)
    assert (root / "contracts/lease.pdf").exists()


def test_keys_are_gone_at_every_depth(load):
    clean = load("10_keys_in_trace").clean
    dirty = {"a": [{"Authorization": "x"}, "sk-live-1234567890abcdef"], "n": 3}
    assert clean(dirty) == {"a": [{"Authorization": "[1 characters]"}, "[secret]"],
                            "n": 3}


def test_the_careful_function_only_gives_reports(load, tmp_path):
    read = load("11_open_any_path").careful(tmp_path)
    (tmp_path / "q1.md").write_text("412")
    assert read("q1.md") == "412"
    for name in ("../.env", ".env", "/etc/passwd"):
        with pytest.raises(ValueError):
            read(name)


@pytest.mark.llm
def test_the_model_uses_a_tool(load, tmp_path):
    drive = load("drive")
    text, trace = load("02_harness").agent(
        "How many bikes did we sell in the first quarter of 2026?",
        drive.tools(drive.make(tmp_path)))
    assert "412" in text and any("read_file" in t["did"] for t in trace)
