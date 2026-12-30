import asyncio
import json
from types import SimpleNamespace as Obj

import httpx
import openai
import pytest
from fastapi.testclient import TestClient

from ai_gateway import app as web
from ai_gateway import core

REQUEST = httpx.Request("POST", "http://a-model")
ASK = {"model": "smart", "messages": [{"role": "user", "content": "Hello?"}],
       "max_tokens": 100}


def piece(text=None, usage=None):
    part = Obj(choices=[Obj(delta=Obj(content=text))] if text else [])
    if usage:
        part.usage = Obj(prompt_tokens=usage[0], completion_tokens=usage[1])
    return part


@pytest.fixture
def models(monkeypatch):
    """Stand-ins. Each one writes two words, or it's in `broken`."""
    state = Obj(called=[], broken=set(), stops=False)

    async def completion(model, **_):
        state.called.append(model)
        if model in state.broken:
            raise openai.APIConnectionError(request=REQUEST)

        async def write():
            yield piece("Good ")
            if state.stops:
                raise openai.APIConnectionError(request=REQUEST)
            yield piece("morning!")
            yield piece(usage=(10, 20))
        return write()

    monkeypatch.setattr(core.litellm, "acompletion", completion)
    return state


@pytest.fixture
def client(monkeypatch, models):
    monkeypatch.setattr(web, "ledger", core.Ledger(":memory:"))
    monkeypatch.setattr(web, "same", core.Same())
    monkeypatch.setattr(web, "pace", core.Pace(30))
    monkeypatch.setattr(web, "door", core.Door(1, 2))
    return TestClient(web.app)


def post(client, budget=1.0, name="cork", body=ASK, key=None):
    key = key or web.ledger.new_key(name, budget)
    return key, client.post("/v1/chat/completions", json=body,
                            headers={"Authorization": f"Bearer {key}"})


def spent():
    return web.ledger.db.execute("SELECT sum(dollars) FROM spent").fetchone()[0]


def test_an_answer_and_its_price(client):
    _, reply = post(client)
    assert reply.json()["choices"][0]["message"]["content"] == "Good morning!"
    assert spent() == pytest.approx((10 * 0.60 + 20 * 2.40) / 1e6)


def test_it_streams_like_openai(client):
    _, reply = post(client, body=ASK | {"stream": True})
    lines = [line[6:] for line in reply.text.splitlines() if line]
    assert lines[-1] == "[DONE]"
    assert "".join(json.loads(line)["choices"][0]["delta"]["content"]
                   for line in lines[:-1]) == "Good morning!"


def test_a_wrong_key_gets_nothing_and_ours_isnt_stored(client, models):
    key, _ = post(client)
    models.called.clear()
    assert post(client, key="sk-guess")[1].status_code == 401 and not models.called
    assert key not in str(web.ledger.db.execute("SELECT * FROM keys").fetchall())


def test_the_budget_stops_before_the_call(client, models):
    _, reply = post(client, budget=0.0001)  # 100 tokens could cost more than that
    assert reply.status_code == 429 and "budget" in reply.json()["error"]["message"]
    assert not models.called


def test_the_second_model_helps_out(client, models):
    models.broken = {"ollama_chat/llama3.3"}
    _, reply = post(client)
    assert reply.json()["model"] == "ollama_chat/llama3.1:8b"
    assert len(models.called) == 2


def test_if_nobody_answers_nobody_pays(client, models):
    models.broken = set(core.MODELS["smart"]["try"])
    assert post(client)[1].status_code == 502
    assert spent() == 0 and web.door.running == 0


def test_the_same_question_is_free_but_only_for_the_same_key(client, models):
    key, _ = post(client)
    before = spent()
    assert post(client, key=key)[1].status_code == 200
    assert spent() == before and len(models.called) == 1
    post(client, name="oslo")
    assert len(models.called) == 2


def test_whoever_hangs_up_pays_for_what_was_written(client):
    async def hang_up():
        web.ledger.new_key("cork", 1.0)
        pieces = web.answer("cork", web.Chat(**ASK))
        await anext(pieces)
        await pieces.aclose()

    asyncio.run(hang_up())
    assert 0 < spent() < 1e-5 and web.door.running == 0


def test_half_an_answer_says_so_and_isnt_kept(client, models):
    models.stops = True
    key, reply = post(client, body=ASK | {"stream": True})
    assert "stopped in the middle" in reply.text and "[DONE]" not in reply.text
    assert post(client, key=key)[1].status_code == 502
    models.stops = False
    assert "morning" in post(client, key=key)[1].text


def test_a_slow_model_loses_its_turn(client, models, monkeypatch):
    real = core.litellm.acompletion

    async def sleepy(model, **more):
        if model == core.MODELS["smart"]["try"][0]:
            await asyncio.sleep(1)
        return await real(model, **more)

    monkeypatch.setattr(core.litellm, "acompletion", sleepy)
    monkeypatch.setitem(core.LIMITS, "first_word", 0.05)
    assert post(client)[1].json()["model"] == core.MODELS["smart"]["try"][1]


def test_too_fast_and_too_strange(client):
    web.pace = core.Pace(1)
    key, _ = post(client)
    assert post(client, key=key)[1].status_code == 429
    assert post(client, key=key, body=ASK | {"tools": []})[1].status_code == 422
    assert post(client, key=key, body=ASK | {"model": "gpt"})[1].status_code == 404


def test_many_at_once_and_each_key_is_known(client):
    """Our load test found this one: a good key got a 401 when four people asked."""
    web.pace, web.door = core.Pace(10_000), core.Door(8, 1000)
    head = {"Authorization": f"Bearer {web.ledger.new_key('cork', 1.0)}"}

    async def rush():
        to_app = httpx.ASGITransport(web.app)
        async with httpx.AsyncClient(transport=to_app, base_url="http://x") as many:
            return await asyncio.gather(*(many.post(
                "/v1/chat/completions", json=ASK | {"max_tokens": 1 + n}, headers=head)
                for n in range(300)))

    assert {reply.status_code for reply in asyncio.run(rush())} == {200}


def test_the_line_has_an_end():
    async def rush():
        door = core.Door(1, 1)

        async def visit():
            async with door:
                await asyncio.sleep(0.01)
        visits = [visit() for _ in range(3)]
        return await asyncio.gather(*visits, return_exceptions=True)

    results = asyncio.run(rush())
    assert [getattr(r, "status", None) for r in results].count(503) >= 1
    assert None in results


@pytest.mark.llm
def test_a_real_model_and_a_real_bill(monkeypatch):
    monkeypatch.setattr(web, "ledger", core.Ledger(":memory:"))
    _, reply = post(TestClient(web.app), body=ASK | {"model": "fast", "max_tokens": 10})
    assert reply.status_code == 200 and 0 < spent() < 0.0001
