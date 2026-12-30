import json
import subprocess
import sys
from importlib import import_module
from pathlib import Path
from types import SimpleNamespace

import pytest

CODE = Path(__file__).parents[1] / "code"
SNIPPETS = sorted(CODE.glob("[0-9]*.py"))
OFFLINE = ["07_cost", "09_bill", "11_waiting"]


@pytest.fixture
def load(monkeypatch):
    """Import snippets by name. Other chapters have files with the same numbers."""
    monkeypatch.syspath_prepend(str(CODE))
    yield import_module
    for name in ["crew", *(p.stem for p in SNIPPETS)]:
        sys.modules.pop(name, None)


@pytest.mark.parametrize("path", SNIPPETS, ids=lambda p: p.stem)
def test_every_snippet_has_a_clean_capture(path):
    out = path.with_suffix(".out.txt").read_text()
    assert out.strip() and "Traceback" not in out


@pytest.mark.parametrize("name", OFFLINE)
def test_snippets_without_a_model_print_the_same_again(name):
    run = subprocess.run([sys.executable, CODE / f"{name}.py"], capture_output=True,
                         text=True, timeout=300)
    assert run.stdout == (CODE / f"{name}.out.txt").read_text()


def test_the_answers_are_in_the_documents(load):
    crew = load("crew")
    good = "\n".join(["Q1: 3,102,000 euros", "A2) 46 %", "Q3. within 60 days",
                      "**Q4:** three months' notice", "Q5: 310,000 euros",
                      "Q6: Liis Paju herself", "Q7: 19 people", "Q8: three of them",
                      "Q9: The steel rusts", "Q10: about 75,000 euros"])
    assert crew.right(good) == list(range(1, 11))
    assert crew.right("Q1: 4.2 million\nQ6: the company\n5. 310,000") == []
    for value in ("3,102,000", "46 %", "60 days", "three months' notice", "310,000",
                  "Owner: Liis Paju", "19 people", "Three of them", "rusts", "75,000"):
        assert any(value in text for text in crew.DOCS.values()), value


def test_an_agent_reads_until_it_answers(load, monkeypatch):
    m, seen = load("01_one_or_many"), []

    def chat(who, messages, tools):
        seen.append(messages[-1]["content"])
        name = ["staff-list.md", "nothing.md", None][len(seen) - 1]
        calls = [SimpleNamespace(id="1", function=SimpleNamespace(
            arguments=json.dumps({"name": name})))] if name else None
        return SimpleNamespace(tool_calls=calls, content="7. 19", model_dump=dict)
    monkeypatch.setattr(m, "chat", chat)
    assert m.agent("0", "?") == "7. 19"
    assert "19 people" in seen[1] and "no document nothing.md" in seen[2]


@pytest.mark.parametrize("fits", [True, False])
def test_two_halves_have_to_fit(load, fits):
    m = load("02_coupled")
    program = (f"def parse(line):\n    n, rest = line.split(' x ')\n"
               f"    price = float(rest.split(' at ')[1])\n"
               f"    return {'(int(n), price)' if fits else '{0: price}'}\n"
               "def total(orders):\n    return sum(n * p for n, p in orders)")
    assert m.works(program, m.TASKS[0][2]) is fits


@pytest.mark.parametrize("stubborn", [True, False])
def test_a_mail_cannot_go_round_forever_and_no_wish_gets_lost(
        load, monkeypatch, stubborn):
    m = load("03_handoff")
    wishes = m.Wishes(wishes=[m.Wish(wish="repair", desk="workshop"),
                              m.Wish(wish="money", desk="accounts")])
    other = {"workshop": "accounts", "accounts": "workshop"}
    monkeypatch.setattr(m, "ask", lambda who, *a, form: wishes if form is m.Wishes
                        else m.Step(answer="hm", who_decides_this=other[who] if stubborn
                                    else who))
    file = m.handle(m.MAIL, m.front_desk(m.MAIL))
    assert file[0].startswith("workshop, repair") and "accounts, money" in file[1]
    assert len(file) == (7 if stubborn else 2)
    assert (file[-1] == "2 still open: a person takes it") == stubborn


def test_the_critic_never_shows_the_claim_to_the_sources(load, monkeypatch):
    m = load("10_wrong_fact")
    claim = "Last year they sold trailers for 4.2 million euros."

    def ask(who, prompt, form):
        if form is m.Question:
            return m.Question(question="How large were the sales?")
        assert claim not in prompt
        if "Annual accounts" in prompt:
            return m.Answer(mentioned=True, quote="Sales | 3,102,000 euros",
                            answer="3,102,000 euros")
        return m.Answer(mentioned=True, quote="made up", answer="7 euros")

    monkeypatch.setattr(m, "ask", ask)
    assert m.check(claim, ["newspaper-article.md"]) == (
        "accounts-2025.md: Sales | 3,102,000 euros")
    assert m.check(claim, ["accounts-2025.md"]) is None  # the others made it up
    assert m.numbers("4.2 million") == m.numbers("4,200,000 euros")


def test_facts_are_counted_as_whole_numbers(load):
    left = load("06_telephone").left
    assert left("sales 3,102,000, 19 people, 46%") == 3
    assert left("13,102,000 euros, 2019, 460") == 0


def test_the_cap_stops_a_family_of_agents(load):
    m = load("09_bill")
    budget, end = m.run(4, tokens=150_000, agents=12)
    assert budget.hired == 12 and end.startswith("stopped")
    assert m.run(3)[1] == "done"


def test_a_circle_is_found_before_the_start(load):
    m = load("11_waiting")
    assert "a circle" in m.order(m.NEEDS)
    assert m.order(m.NEEDS | {"contracts": []}).endswith("price")


@pytest.mark.llm
def test_one_call_finds_most_of_the_answers(load):
    m = load("01_one_or_many")
    text = m.ask("0", "\n\n".join(m.DOCS.values()) + "\n\n" + m.questions() + "\n\n"
                 + m.FORM)
    assert len(m.right(text)) >= 7
