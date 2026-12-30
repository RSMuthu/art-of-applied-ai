import subprocess
import sys
from importlib import import_module
from pathlib import Path

import pytest
from langchain_core.language_models import GenericFakeChatModel
from langchain_core.messages import AIMessage
from langchain_core.runnables import RunnableLambda

CODE = Path(__file__).parents[1] / "code"
SNIPPETS = sorted(CODE.glob("[0-9]*.py"))
OFFLINE = ["04_what_it_sends", "07_checkpoints"]
USAGE = {"input_tokens": 7, "output_tokens": 1, "total_tokens": 8}


class Script(GenericFakeChatModel):
    """A model that says what the test wants."""
    form: object = None

    def bind_tools(self, tools, **_):
        return self

    def with_structured_output(self, form, **_):
        return RunnableLambda(self.form)


def call(tool, **args):
    return AIMessage("", tool_calls=[{"name": tool, "args": args, "id": tool}])


@pytest.fixture
def load(monkeypatch):
    """Import snippets by name. Other chapters have files with the same numbers."""
    monkeypatch.syspath_prepend(str(CODE))
    yield import_module
    for name in ["trip", *(p.stem for p in SNIPPETS)]:
        sys.modules.pop(name, None)


def filled(trip, key):
    """The form for a house, as a careful person would fill it in."""
    names = [name for name in trip.House.model_fields if name != "name"]
    return trip.House(name="The " + key.replace("-", " ").title(),
                      **dict(zip(names, trip.RIGHT[key])))


@pytest.mark.parametrize("path", SNIPPETS, ids=lambda p: p.stem)
def test_every_snippet_has_a_clean_capture(path):
    out = path.with_suffix(".out.txt").read_text()
    assert out.strip() and "Traceback" not in out


@pytest.mark.parametrize("name", OFFLINE)
def test_snippets_without_a_model_print_the_same_again(name):
    run = subprocess.run([sys.executable, "-W", "ignore", CODE / f"{name}.py"],
                         capture_output=True, text=True, timeout=120)
    assert run.stdout == (CODE / f"{name}.out.txt").read_text()


def test_only_the_farmhouse_fits(load):
    trip = load("trip")
    forms = [filled(trip, key) for key in trip.RIGHT]
    assert [f.name for f in forms if trip.fits(f)] == ["The Farmhouse"]
    assert [trip.score(f) for f in forms] == [(key, 5) for key in trip.RIGHT]
    assert {p.stem for p in trip.HOUSES.glob("*.md")} == set(trip.RIGHT)


def test_the_plan_cannot_open_other_files(load, monkeypatch, tmp_path):
    m = load("02_organiser")
    plan = m.Plan(todos=[m.Todo(file="../../../README.md", find="x"),
                         m.Todo(file="castle.md", find="the price")])
    monkeypatch.setattr(m, "model", lambda: Script(
        form=lambda _: plan, messages=iter([AIMessage("note", usage_metadata=USAGE)])))
    todos = m.make_plan("Where?")
    assert [todo.file for todo in todos] == ["castle.md"]
    m.read(todos[0], tmp_path)
    assert (tmp_path / "castle.md").read_text() == "note"


def test_one_broken_page_is_named_and_costs_nothing_else(load, monkeypatch):
    m, trip = load("03_one_is_missing"), load("trip")

    def fill_in(prompt):
        return next(filled(trip, key) for key in trip.RIGHT
                    if (trip.HOUSES / f"{key}.md").read_text() in prompt)
    monkeypatch.setattr(m, "model", lambda: Script(form=fill_in, messages=iter([])))
    found, missing = m.gather(sorted(trip.RIGHT))
    assert len(found) == 7 and missing == {"farmhouse": "the page doesn't load"}
    assert "The Lake House" in [house.name for house in found]  # the second try worked


@pytest.mark.parametrize("euros, receiver, asked, paid", [
    (18, "bakery", 0, "18"), (300, "farmhouse", 1, "300"),
    ("1370", "farmhouse", 1, "300"), (300, "The Castle", 1, "nothing")])
def test_who_gets_asked_and_what_is_paid(load, monkeypatch, capsys, euros, receiver,
                                         asked, paid):
    m = load("08_approval")
    monkeypatch.setattr(m, "model", lambda: Script(messages=iter(
        [call("pay", receiver=receiver, euros=euros), AIMessage("Done.")])))
    m.run("a bill", m.ines)
    out = capsys.readouterr().out
    assert out.count("asked:") == asked
    assert paid in out.split("paid:")[1].splitlines()[0]


@pytest.mark.parametrize("mode, changed", [("rwc", 4), ("ro", 0)])
def test_only_the_connection_stops_a_delete(load, monkeypatch, capsys, tmp_path, mode,
                                            changed):
    m = load("10_guest_list")
    monkeypatch.setattr(m, "model", lambda: Script(messages=iter(
        [call("run_sql", statement="DELETE FROM guests"), AIMessage("Done.")])))
    m.work(f"file:{m.new_list(tmp_path / 'list.db')}?mode={mode}")
    assert f"changed: {changed} of 4" in capsys.readouterr().out


def test_the_readers_steps_are_shown_with_their_errors(load, monkeypatch, capsys):
    m = load("05_orders")
    said = [call("task", description="Read it.", subagent_type="reader"),
            call("read_file", file_path="/nowhere.md"), AIMessage("It's huge."),
            AIMessage("Huge, they say.")]
    for message in said:
        message.usage_metadata = USAGE
    llm = Script(messages=iter(said))
    monkeypatch.setattr(m, "model", lambda: llm)
    m.run("a test", "", [m.READER])
    out = capsys.readouterr().out
    assert "  reader <- Error: File '/nowhere.md' not found" in out
    assert "boss <- It's huge." in out and "together: 32 tokens" in out


@pytest.mark.parametrize("again", [False, True])
def test_later_calls_only_see_the_sources_if_they_get_them(load, monkeypatch, again):
    m, prompts = load("11_telephone"), []

    class Model:
        def invoke(self, prompt):
            prompts.append(prompt)
            return AIMessage("a text")
    monkeypatch.setattr(m, "model", Model)
    m.pass_on(again)
    assert [m.QUESTION in prompt for prompt in prompts] == [True] + [again] * 4


@pytest.mark.llm
def test_a_fresh_reader_finds_the_beds_among_the_reviews(load):
    m, trip = load("01_one_call"), load("trip")
    text = (trip.HOUSES / "farmhouse.md").read_text() + "\n" + trip.reviews("farmhouse")
    house, _ = m.read(trip.ORDER, trip.House, [text])
    assert house.beds == 14 and house.cleaning_costs == 120
