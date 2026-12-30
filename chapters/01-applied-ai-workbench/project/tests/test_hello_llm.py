import asyncio
import json
from types import SimpleNamespace as NS

import litellm
import pytest
from fastapi.testclient import TestClient

from hello_llm import app as service


def fake_model(*pieces, error=None, opens=True, reason="stop"):
    """Stand-in for litellm.acompletion: streams the pieces, then usage or an error."""
    async def stream():
        for text in pieces:
            yield NS(choices=[NS(delta=NS(content=text), finish_reason=None)])
        if error:
            raise error
        yield NS(choices=[NS(delta=NS(content=None), finish_reason=reason)])
        yield NS(choices=[], usage=NS(prompt_tokens=9, completion_tokens=len(pieces)))

    async def acompletion(**kwargs):
        if not opens:
            raise error
        await asyncio.sleep(0.05)  # a real model is silent before its first word
        return stream()
    return acompletion


def post(monkeypatch, model, text="hi"):
    monkeypatch.setattr(service.litellm, "acompletion", model)
    return TestClient(service.app).post("/chat", json={"text": text})


def logged(capsys):
    return json.loads(capsys.readouterr().out.splitlines()[-1])


def test_streams_text_then_done_and_logs_tokens(monkeypatch, capsys):
    r = post(monkeypatch, fake_model("Hel", "lo"))
    assert r.text.count("event: text") == 2 and 'event: done\ndata: "ok"' in r.text
    line = logged(capsys)
    assert (line["outcome"], line["tokens_in"], line["tokens_out"]) == ("ok", 9, 2)
    assert line["first_s"] >= 0.05  # the clock starts before the stream opens
    assert "hi" not in line.values()  # the user's text stays out of the log


def test_no_model_is_a_503_not_an_empty_200(monkeypatch):
    model = fake_model(error=ConnectionError("down"), opens=False)
    assert post(monkeypatch, model).status_code == 503


def test_oversized_prompt_is_a_400(monkeypatch):
    error = litellm.exceptions.BadRequestError("too long", "m", "ollama_chat")
    assert post(monkeypatch, fake_model(error=error, opens=False)).status_code == 400


def test_error_mid_stream_reaches_the_client(monkeypatch, capsys):
    r = post(monkeypatch, fake_model("Hel", error=ConnectionError("down")))
    assert r.status_code == 200 and 'event: error\ndata: "ConnectionError"' in r.text
    assert logged(capsys)["outcome"] == "ConnectionError"


def test_deadline_stops_the_answer(monkeypatch, capsys):
    monkeypatch.setattr(service, "DEADLINE", 0)
    r = post(monkeypatch, fake_model("Hel", "lo"))
    assert r.text.count("event: text") == 1 and logged(capsys)["outcome"] == "deadline"


def test_an_answer_cut_by_the_token_cap_says_so(monkeypatch, capsys):
    r = post(monkeypatch, fake_model("Hel", reason="length"))
    assert 'event: done\ndata: "cut_off"' in r.text
    assert logged(capsys)["outcome"] == "cut_off"


def test_input_is_capped():
    client = TestClient(service.app)
    assert client.post("/chat", json={"text": "x" * 20_001}).status_code == 422
    assert client.post("/chat", json={"text": ""}).status_code == 422


def test_refuses_to_start_on_another_build(monkeypatch):
    async def moved(path):
        return {"digest": "bbbb"}
    monkeypatch.setattr(service, "MODEL_DIGEST", "aaaa")
    monkeypatch.setattr(service, "ollama_model", moved)
    with pytest.raises(RuntimeError, match="not the tested build"):
        with TestClient(service.app):
            pass


@pytest.mark.llm
def test_live_service(capsys):
    with TestClient(service.app) as client:  # runs the warm-up
        assert client.get("/health").json()["loaded"] is True
        r = client.post("/chat", json={"text": "Say hello."})
        assert "event: text" in r.text and logged(capsys)["tokens_out"] > 0
        too_long = client.post("/chat", json={"text": "7 " * 10_000})
        assert too_long.status_code == 400
