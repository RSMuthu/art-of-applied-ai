import runpy
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

CODE = Path(__file__).resolve().parent.parent / "code"


def load(name):
    return runpy.run_path(str(CODE / name), run_name="snippet")


@pytest.mark.parametrize("snippet", sorted(p.name for p in CODE.glob("[0-9]*.py")))
def test_every_snippet_has_a_clean_capture(snippet):
    out = CODE / snippet.replace(".py", ".out.txt")  # written by `make outputs CH=01`
    assert out.exists() and out.read_text().strip() and "Traceback" not in out.read_text()


def test_late_fee_counts_only_full_periods():
    fee = load("04_swap_model.py")["late_fee"]
    assert [fee(80, d) for d in (0, 29, 30, 45, 60)] == [0, 0, 1.6, 1.6, 3.2]


def test_gateway_sends_the_ollama_setting_to_the_hosted_provider(capsys):
    runpy.run_path(str(CODE / "03_gateway.py"), run_name="__main__")
    hosted = capsys.readouterr().out.split("# anthropic/")[1]
    # If this fails, LiteLLM stopped forwarding num_ctx, and the text is wrong.
    assert '"num_ctx": 8192' in hosted and '"temperature"' not in hosted


def test_endpoint_caps_input_and_reports_a_dead_model_server(monkeypatch):
    snippet = load("06_endpoint.py")
    client = TestClient(snippet["app"])
    assert client.post("/chat", json={"text": "x" * 4001}).status_code == 422
    monkeypatch.setenv("OLLAMA_API_BASE", "http://127.0.0.1:9")  # nothing listens here
    assert client.post("/chat", json={"text": "hi"}).status_code == 503


# The rest need a 42 GB model, nginx or some time. `make outputs CH=01` runs them.
@pytest.mark.llm
@pytest.mark.parametrize("snippet", [
    "01_raw_call.py", "06_endpoint.py", "09_cold_start.py", "10_lost_context.py",
    "12_moved_tag.py",
])
def test_quick_snippets_run(snippet, capsys):
    runpy.run_path(str(CODE / snippet), run_name="__main__")
    assert capsys.readouterr().out.strip()
