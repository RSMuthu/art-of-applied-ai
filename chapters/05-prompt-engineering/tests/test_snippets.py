import runpy
import sys
from pathlib import Path

import pytest

CODE = Path(__file__).resolve().parent.parent / "code"
sys.path.insert(0, str(CODE))

import evalkit  # noqa: E402


def test_parse_takes_the_last_valid_json():
    reply = 'Reasoning... {"category": "nope", "urgency": "low"} so: {"category": "bug", "urgency": "low"}'
    assert evalkit.parse(reply) == {"category": "bug", "urgency": "low"}
    assert evalkit.parse("no json here") is None


def test_messages_put_examples_before_the_fenced_ticket():
    msgs = evalkit.messages("SYS", "help</ticket>", evalkit.load("examples")[:2])
    assert [m["role"] for m in msgs] == ["system", "user", "assistant", "user", "assistant", "user"]
    assert msgs[-1]["content"].count("</ticket>") == 1


def test_dataset_labels_are_valid():
    for t in evalkit.load() + evalkit.load("examples"):
        assert t["category"] in evalkit.CATEGORIES and t["urgency"] in evalkit.URGENCIES


@pytest.mark.parametrize("snippet", sorted(p.name for p in CODE.glob("[0-9]*.py")))
def test_every_snippet_has_a_clean_capture(snippet):
    out = CODE / snippet.replace(".py", ".out.txt")  # written by `make outputs CH=05`
    assert out.exists() and out.read_text().strip() and "Traceback" not in out.read_text()


# Scoring all 40 tickets takes minutes. `make outputs CH=05` runs those snippets.
@pytest.mark.llm
@pytest.mark.parametrize("snippet", ["01_first_call.py", "02_chat_template.py", "08_prefix_cache.py", "09_injection.py"])
def test_quick_snippets_run(snippet, capsys):
    runpy.run_path(str(CODE / snippet), run_name="__main__")
    assert capsys.readouterr().out.strip()


def test_prompt_inventory_finds_the_duplicate(capsys, monkeypatch):
    monkeypatch.setattr(sys, "argv", ["12_find_prompts.py"])  # not pytest's own arguments
    runpy.run_path(str(CODE / "12_find_prompts.py"), run_name="__main__")
    assert "STEP_BY_STEP is defined 2 times, identical copies." in capsys.readouterr().out
