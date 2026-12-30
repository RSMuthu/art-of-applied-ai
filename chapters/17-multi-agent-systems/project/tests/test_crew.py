"""The whole crew without a model: a function plays everybody."""

import pytest
from due_diligence.crew import (Answer, Brief, Crew, Finding, Findings, Meter,
                                OverBudget, Question, Split)

DOCS = {"accounts.md": "# Accounts\n| Sales | 3,102,000 euros |",
        "newspaper.md": "# Article\nLast year the sales were 4.2 million euros.",
        "staff.md": "# Staff\n19 people work here."}


@pytest.fixture
def folder(tmp_path):
    for name, text in DOCS.items():
        (tmp_path / name).write_text(text)
    return tmp_path


def play(answers, briefs=None):
    """What each kind of question gets as an answer. The text can change with time."""
    texts = iter(answers)

    def model(prompt, form):
        if form is Split:
            return Split(briefs=briefs or [
                Brief(topic="money", find="x", documents=["accounts.md", "nothing.md"]),
                Brief(topic="press", find="x", documents=["newspaper.md"]),
                Brief(topic="people", find="x", documents=["staff.md"])]), 10
        if form is Findings:
            quote = {"# Acc": "Sales 3,102,000 euros",
                     "# Art": "sales were 4.2 million",
                     "# Sta": "20 people work here"}[prompt[:5]]
            return Findings(findings=[Finding(claim=f"The sales: {quote}",
                                              quote=quote)]), 10
        if form is Question:
            return Question(question="How high were the sales?"), 10
        if form is Answer:
            assert "Somebody says" not in prompt
            known = {"# Acc": ("Sales | 3,102,000 euros", "3,102,000 euros"),
                     "# Art": ("a quote that isn't there", "4.1 million")}
            quote, answer = known.get(prompt[:5], ("", "It has 19 people"))
            return Answer(mentioned=True, quote=quote, answer=answer), 10
        return next(texts), 10
    return model


def test_the_whole_way(folder):
    report = Crew(folder, play(["They sold for 3,102,000 euros [1]."])).run("Sales?")
    # The staff finding has a quote that isn't in the document, so it's gone.
    assert [f.document for f in report.findings] == ["accounts.md", "newspaper.md"]
    assert report.conflicts == {2: ("accounts.md", "Sales | 3,102,000 euros")}
    assert "The sources disagree" in str(report) and not report.unproven
    assert report.spent == {"lead": 20, "money": 10, "press": 10, "people": 10,
                            "critic": 50}
    assert "Found, and not in the answer" in str(report)


def test_every_document_has_exactly_one_reader(folder):
    briefs = [Brief(topic="a", find="x", documents=["staff.md", "staff.md", "../key"]),
              Brief(topic="b", find="x", documents=["staff.md"])]
    plan = Crew(folder, play([], briefs)).split("?")
    assert sorted(d for b in plan for d in b.documents) == sorted(DOCS)


def test_a_sentence_without_a_source_goes_back_once(folder):
    first, second = "It has 19 people. Sales are fine [1].", "Sales are fine [1]."
    assert Crew(folder, play([first, second])).run("?").text == second
    report = Crew(folder, play([first, first])).run("?")
    assert report.unproven == ["It has 19 people."]


@pytest.mark.parametrize("text, bad", [
    ("Sales were 3 million [1]. Staff is 19 [2].", 0), ("Sales were 3 million.", 1),
    ("It's a nice company.", 0), ("A claim [9].", 1),
    ("**Three risks:**\n\n1. Sales fell by 3% [1, 2].\n2. It has 19 people.", 1)])
def test_which_sentences_have_no_source(text, bad):
    assert len(Crew.unproven(text, 2)) == bad


def test_the_budget_counts_all_agents(folder):
    with pytest.raises(OverBudget, match="lead"):
        Crew(folder, play([""]), budget=35).run("?")
    meter = Meter(20)
    meter.add("a", 15)
    with pytest.raises(OverBudget):
        meter.add("b", 6)


def test_an_empty_folder_is_an_error(tmp_path):
    with pytest.raises(ValueError):
        Crew(tmp_path)
