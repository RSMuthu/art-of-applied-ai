from types import SimpleNamespace

import numpy as np
import pytest

from ticket_priority import compare, core, data

TEXTS = ["my card was stolen", "someone stole my card", "card stolen please block it",
         "how do I add a logo", "how do I change the logo", "where do I add my logo"]
MODEL = core.train(TEXTS, ["high"] * 3 + ["low"] * 3)


def reply(text):
    message = SimpleNamespace(message=SimpleNamespace(content=text))
    return lambda **kwargs: SimpleNamespace(choices=[message], usage=None)


def test_the_classifier_learns_from_six_messages():
    priority, sure = core.ask_classifier(MODEL, "help, my card was stolen")
    assert priority == "high" and 0.5 < sure < 1


@pytest.mark.parametrize("said, priority",
                         [("Normal.", "normal"), ("It depends", None)])
def test_only_a_known_priority_counts(monkeypatch, said, priority):
    monkeypatch.setattr(core.litellm, "completion", reply(said))
    assert core.ask_llm("hello")[0] == priority


def test_the_llm_decides_only_where_the_classifier_is_unsure():
    guess, sure = np.array(["high", "low", "low"]), np.array([0.9, 0.5, 0.5])
    answer = np.array(["normal", "normal", None], dtype=object)
    both, asked = compare.together(guess, sure, answer)
    assert both.tolist() == ["high", "normal", "low"]
    assert asked.tolist() == [False, True, True]


def test_topics_become_priorities():
    topics = ("lost_or_stolen_card", "top_up_failed", "exchange_rate")
    assert [data.priority(t) for t in topics] == ["high", "normal", "low"]


def test_a_changed_download_is_refused(monkeypatch, tmp_path):
    (tmp_path / "banking77_test.csv").write_text("text,category\nhi,exchange_rate\n")
    monkeypatch.setattr(data, "DATA", tmp_path)
    with pytest.raises(SystemExit):
        data.load("test")


@pytest.mark.llm
def test_live_llm_sees_that_a_stolen_card_is_urgent():
    priority, usage = core.ask_llm("My card was stolen and someone is using it!")
    assert priority == "high" and usage.prompt_tokens > 0
