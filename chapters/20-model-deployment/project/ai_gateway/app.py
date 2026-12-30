"""uv run fastapi dev ai_gateway/app.py. It speaks like OpenAI, so any client works."""

import json
import logging
import os
import time
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, Header
from fastapi.responses import JSONResponse, PlainTextResponse, StreamingResponse
from pydantic import BaseModel, Field

from ai_gateway import core

logging.basicConfig(format="%(message)s")
core.log.setLevel(logging.INFO)
DATA = core.HERE / "data"
DATA.mkdir(exist_ok=True)
app = FastAPI(title="ai-gateway")
ledger = core.Ledger(os.getenv("GATEWAY_DB", DATA / "gateway.db"))
door = core.Door(core.LIMITS["seats"], core.LIMITS["line"])
pace, same = core.Pace(core.LIMITS["per_minute"]), core.Same()


class Message(BaseModel):
    role: Literal["system", "user", "assistant"]
    content: str = Field(max_length=100_000)


class Chat(BaseModel, extra="forbid"):  # nobody should believe that we do more
    model: str
    messages: list[Message] = Field(min_length=1, max_length=200)
    max_tokens: int = Field(500, ge=1, le=2000)
    temperature: float = Field(0, ge=0, le=2)
    stream: bool = False


@app.exception_handler(core.Refused)
def refused(_, error):
    wait = {"Retry-After": "10"} if error.status == 503 else {}
    return JSONResponse({"error": {"message": str(error)}}, error.status, wait)


async def owner(authorization: Annotated[str, Header()] = ""):
    # Keep the `async`. Without it, several threads would share one connection.
    return ledger.owner(authorization.removeprefix("Bearer "))


async def answer(name, chat):
    """Yields (model, text). Holds a seat, and settles the bill in any case."""
    messages = [message.model_dump() for message in chat.messages]
    read = sum(len(message["content"]) for message in messages) // 3  # a careful guess
    held = core.cost(chat.model, read, chat.max_tokens)
    month, start = ledger.reserve(name, held), time.perf_counter()
    first, written, model = 0.0, 0, None
    try:
        async with door:
            async for model, part in core.write(
                    core.MODELS[chat.model]["try"], messages,
                    max_tokens=chat.max_tokens, temperature=chat.temperature):
                text = part.choices[0].delta.content if part.choices else None
                if text:
                    first, written = first or time.perf_counter() - start, written + 1
                    yield model, text
                if usage := getattr(part, "usage", None):
                    read, written = usage.prompt_tokens, usage.completion_tokens
    finally:  # also if somebody hangs up in the middle. They pay for what was written
        paid = core.cost(chat.model, read, written) if model else 0.0
        ledger.give_back(name, month, held - paid)
        core.log.info("%s %s: %d + %d tokens, first %.1f s, all %.1f s, $%.6f", name,
                      model, read, written, first, time.perf_counter() - start, paid)


@app.post("/v1/chat/completions")
async def chat_completions(chat: Chat, name: Annotated[str, Depends(owner)]):
    if chat.model not in core.MODELS:
        raise core.Refused(404, f"Choose one of: {', '.join(core.MODELS)}.")
    pace.check(name)
    question = name, chat.model_dump_json(exclude={"stream"})
    if not chat.temperature and (kept := same.get(question)):
        pieces = one_piece(*kept)
    else:
        pieces = answer(name, chat)
        try:
            begin = await anext(pieces)  # if it's a no, we want a real status code
        except StopAsyncIteration:
            raise core.Refused(502, "The model has said nothing.") from None
        pieces = keep(question, begin, pieces)
    if chat.stream:
        return StreamingResponse(events(pieces), media_type="text/event-stream")
    parts = [piece async for piece in pieces]
    return {"object": "chat.completion", "model": parts[0][0], "choices": [
        {"index": 0, "finish_reason": "stop", "message":
         {"role": "assistant", "content": "".join(text for _, text in parts)}}]}


async def one_piece(model, text):
    yield model, text


async def keep(question, begin, rest):
    text = [begin[1]]
    yield begin
    async for model, piece in rest:
        text.append(piece)
        yield model, piece
    same.put(question, (begin[0], "".join(text)))  # only if it's complete


async def events(pieces):
    try:
        async for model, text in pieces:
            part = {"object": "chat.completion.chunk", "model": model, "choices": [
                {"index": 0, "delta": {"content": text}, "finish_reason": None}]}
            yield f"data: {json.dumps(part)}\n\n"
        yield "data: [DONE]\n\n"
    except core.Refused as error:  # the status was 200 long ago, so we say it in here
        yield f"data: {json.dumps({'error': {'message': str(error)}})}\n\n"


@app.get("/metrics")
def metrics():
    """What a scaler wants to know. The names are ours, the format is Prometheus."""
    return PlainTextResponse(f"gateway_waiting {door.waiting}\n"
                             f"gateway_running {door.running}\n")
