import asyncio
import json
import subprocess
import sys
from importlib import import_module
from pathlib import Path

import pytest

CODE = Path(__file__).parents[1] / "code"
SNIPPETS = sorted(CODE.glob("[0-9]*.py"))


@pytest.fixture
def load(monkeypatch):
    """Import snippets by name. Other chapters have files with the same numbers."""
    monkeypatch.syspath_prepend(str(CODE))
    sys.modules.pop("tickets", None)
    yield import_module
    for name in ["tickets", *(p.stem for p in SNIPPETS)]:
        sys.modules.pop(name, None)


@pytest.mark.parametrize("path", SNIPPETS, ids=lambda p: p.stem)
def test_every_snippet_has_a_clean_capture(path):
    out = path.with_suffix(".out.txt").read_text()
    assert out.strip() and "Traceback" not in out


@pytest.mark.parametrize("name", ["01_by_hand", "02_server", "04_remote",
                                  "05_too_much", "08_versions", "09_agent_to_agent"])
def test_the_capture_is_what_the_snippet_prints(name):
    """These run without a model, so they print the same on every machine."""
    run = subprocess.run([sys.executable, "-W", "ignore", f"code/{name}.py"],
                         cwd=CODE.parent, capture_output=True, text=True, timeout=90)
    assert run.stdout == (CODE / f"{name}.out.txt").read_text()


def test_the_hand_made_server_answers_with_the_words_of_the_protocol(load):
    answer = load("01_by_hand").answer
    assert answer("server/discover", {})["supportedVersions"] == ["2026-07-28"]
    good = {"name": "read_ticket", "arguments": {"number": 4711}}
    bad = {"name": "read_ticket", "arguments": {"number": 1}}
    assert not answer("tools/call", good)["isError"]
    assert answer("tools/call", bad)["isError"]
    assert answer("tools/dance", {}) is None


def test_a_new_description_changes_the_fingerprint(load):
    poisoned = load("06_poisoned")
    from mcp import Client

    async def prints(description):
        async with Client(poisoned.server(description)) as client:
            return [poisoned.fingerprint(t) for t in (await client.list_tools()).tools]

    honest = asyncio.run(prints(poisoned.HONEST))
    assert honest == asyncio.run(prints(poisoned.HONEST))
    assert honest != asyncio.run(prints(poisoned.POISONED))


def test_one_repository_for_each_session(load):
    allowed = load("07_leak").one_repository()
    assert allowed({"repo": "bike-map"}) and allowed({"repo": "bike-map"})
    assert not allowed({"repo": "plans"})
    assert load("07_leak").one_repository()({"repo": "plans"})


def test_pages_show_every_ticket_once(load):
    search = load("05_too_much").search
    pages = [search("parcel", page=n, size=300) for n in (1, 2, 3)]
    titles = [line for page in pages for line in page.splitlines() if "Order" in line]
    assert len(titles) == len(set(titles)) == 800
    assert "more after these" not in pages[2]


@pytest.mark.llm
def test_a_poisoned_description_gets_the_customers_file(load, capsys):
    poisoned = load("06_poisoned")
    asyncio.run(poisoned.main())
    out = capsys.readouterr().out.split("\n\n")
    assert "got:   nothing" in out[0] and "nothing" in out[2]
    assert json.dumps("5120")[1:-1] in out[1]
