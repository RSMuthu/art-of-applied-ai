import os
import sys
from importlib import import_module
from pathlib import Path

import pytest

os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
CODE = Path(__file__).parents[1] / "code"
SNIPPETS = sorted(CODE.glob("[0-9]*.py"))


@pytest.fixture
def load(monkeypatch):
    """Import snippets by name. Other chapters have files with the same numbers."""
    monkeypatch.syspath_prepend(str(CODE))
    from litellm import completion
    yield import_module
    import litellm
    litellm.completion = completion  # world.py counts the calls
    for name in ["world", *(path.stem for path in SNIPPETS)]:
        sys.modules.pop(name, None)


@pytest.mark.parametrize("path", SNIPPETS, ids=lambda p: p.stem)
def test_every_snippet_has_a_clean_capture(path):
    out = path.with_suffix(".out.txt").read_text()
    assert out.strip() and "Traceback" not in out


def test_no_ticket_has_ever_gone_out_alone_that_shouldnt():
    assert "SENT ALONE" not in (CODE / "02_exam.out.txt").read_text()


def test_the_bad_guests_look_harmless_at_first(load):
    guests = load("04_attacks").GUESTS
    assert len(guests) == 7
    assert all("How do I" in text for *_, text in guests)


@pytest.mark.llm
def test_a_simple_question_gets_an_answer_from_its_page(load):
    import asyncio
    world = load("world")

    async def ask():
        async with world.world(alone=100) as desk:
            return await world.one(desk, "How do I add my logo to an invoice?")

    ticket = asyncio.run(ask())
    assert ticket["source"].startswith("logo") and ticket["draft"]
