"""The whole desk without a model: a script plays the reader and the editor."""

import pytest
from langchain_core.language_models import GenericFakeChatModel
from langchain_core.messages import AIMessage
from langchain_core.runnables import RunnableLambda
from research_desk.desk import Desk, Note, Plan

QUOTE = "The weekend costs 1,420 euros."


class Script(GenericFakeChatModel):
    forms: list = []

    def bind_tools(self, tools, **_):
        return self

    def with_structured_output(self, form, **_):
        return RunnableLambda(lambda _: self.forms.pop(0))


def call(name, **args):
    return AIMessage("", tool_calls=[{"name": name, "args": args, "id": name}])


def publish(text):
    return call("publish", report=text)


@pytest.fixture
def desk(tmp_path):
    documents = tmp_path / "documents"
    documents.mkdir()
    (documents / "old-mill.md").write_text(f"# The Old Mill\nThe wheel turns.\n{QUOTE}")
    (documents / "castle.md").write_text("# The Castle\nTwenty beds.")

    def build(forms=(), messages=()):
        plan = Plan(files=["old-mill.md"])
        desk = Desk(tmp_path / "job", Script(messages=iter(messages),
                                             forms=[plan, *forms]))
        desk.plan("What does it cost?", documents, tmp_path / "out")
        return desk
    return build


def published(desk):
    return [path.read_text() for path in (desk.folder.parent / "out").glob("*")]


def test_plan_ignores_paths_that_are_not_there(tmp_path):
    (tmp_path / "a.md").write_text("A")
    (tmp_path / "b.md").write_text("B")
    plan = Plan(files=["../../secret.md", "a.md"])
    desk = Desk(tmp_path / "job", Script(messages=iter([]), forms=[plan]))
    desk.plan("?", tmp_path, tmp_path / "out")
    assert desk.job["files"] == ["a.md"]
    assert desk.job["skipped"] == ["b.md"]


def test_a_quote_has_to_be_in_the_document(desk):
    wrong, right = (Note(summary="1,420 euros", quote=q) for q in ("Cheap!", QUOTE))
    d = desk([wrong, right])
    list(d.read())
    assert QUOTE in (d.folder / "notes" / "old-mill.md").read_text()


def test_without_a_quote_the_note_says_so(desk):
    d = desk([Note(summary="1,420", quote="It's cheap.")] * 2)
    list(d.read())
    assert "Read the document yourself" in (
        d.folder / "notes" / "old-mill.md").read_text()


def test_a_second_start_reads_nothing_twice(desk):
    d = desk([Note(summary="1,420 euros", quote=QUOTE)])
    list(d.read())
    assert list(d.read()) == ["old-mill.md"]  # there's no second answer in the script


def test_nothing_goes_out_before_a_person_says_yes(desk):
    d = desk(messages=[publish("1,420 euros")])
    assert d.edit() == "1,420 euros"
    assert published(d) == []
    assert d.edit() == "1,420 euros"  # asking again changes nothing, and calls no model
    assert d.decide(True) is None
    assert published(d) == ["1,420 euros"]


def test_a_no_goes_back_to_the_editor_with_the_reason(desk):
    d = desk(messages=[publish("cheap"), publish("1,420 euros")])
    d.edit()
    assert d.decide(False, "name the price") == "1,420 euros"
    assert published(d) == []


def test_only_the_report_that_was_shown_gets_published(desk):
    two = AIMessage("", tool_calls=publish("1,420 euros").tool_calls + [
        {"name": "publish", "args": {"report": "90 euros"}, "id": "second"}])
    d = desk(messages=[two, AIMessage("Done.")])
    assert d.edit() == "1,420 euros"
    d.decide(True)
    assert published(d) == ["1,420 euros"]


def test_a_yes_without_a_question_publishes_nothing(desk):
    d = desk(messages=[AIMessage("I'd rather talk about it.")])
    assert d.edit() is None
    assert d.decide(True) is None
    assert published(d) == []


def test_after_a_crash_the_editor_goes_on(desk):
    d = desk()  # the model says nothing at all, and that raises an error
    with pytest.raises(Exception):
        d.edit()
    d.llm = Script(messages=iter([publish("1,420 euros")]))
    assert d.edit() == "1,420 euros"
