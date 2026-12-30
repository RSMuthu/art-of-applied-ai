"""A streaming chat service with limits: uv run fastapi dev hello_llm/app.py"""

import json
import os
import time
from contextlib import asynccontextmanager

# Skip LiteLLM's price-list download at import.
os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
import httpx  # noqa: E402
import litellm  # noqa: E402
from fastapi import Depends, FastAPI, HTTPException  # noqa: E402
from fastapi.sse import EventSourceResponse, ServerSentEvent  # noqa: E402
from pydantic import BaseModel, Field  # noqa: E402

litellm.suppress_debug_info = True
MODEL = os.getenv("COURSE_MODEL", "ollama_chat/llama3.1:8b")
OLLAMA = os.getenv("OLLAMA_API_BASE", "http://localhost:11434")
MODEL_DIGEST = os.getenv("MODEL_DIGEST")  # optional: refuse to start on another build
MAX_TOKENS = 500  # longest answer
SILENCE = 30  # seconds between two chunks
DEADLINE = 60  # seconds for the whole answer

LOCAL = MODEL.startswith("ollama")
# LiteLLM forwards unknown settings to any provider, so hosted models get none of these.
SETTINGS = {
    "num_ctx": 8192,
    "keep_alive": "30m",
    "extra_body": {"truncate": False},  # an oversized prompt is an error, not a guess
} if LOCAL else {}


async def ollama_model(path):
    """This service's model as listed by Ollama at /api/tags or /api/ps, or None."""
    name = MODEL.split("/", 1)[1]
    name = name if ":" in name else f"{name}:latest"
    async with httpx.AsyncClient(base_url=OLLAMA, timeout=5) as client:
        models = (await client.get(path)).raise_for_status().json()["models"]
    return next((m for m in models if m["name"] == name), None)


async def complete(messages, **settings):
    return await litellm.acompletion(
        model=MODEL, messages=messages, timeout=SILENCE, **SETTINGS, **settings
    )


@asynccontextmanager
async def lifespan(app):
    if LOCAL and MODEL_DIGEST:
        found = await ollama_model("/api/tags")
        if not found or not found["digest"].startswith(MODEL_DIGEST):
            raise RuntimeError(f"{MODEL} is not the tested build {MODEL_DIGEST}")
    if LOCAL:
        try:  # load the model now, so no user waits for it
            await complete([{"role": "user", "content": "hi"}], max_tokens=1)
        except Exception as e:  # start anyway: /health reports it, /chat returns 503
            print(json.dumps({"event": "warm_up_failed", "error": type(e).__name__}))
    yield


app = FastAPI(title="hello-llm", lifespan=lifespan)


class Question(BaseModel):
    text: str = Field(min_length=1, max_length=20_000)  # untrusted: cap it


async def open_stream(question: Question):
    """Runs before the response starts, so failures still get a real status code."""
    start = time.perf_counter()  # most of the wait for the first word happens here
    try:
        return start, await complete(
            [{"role": "user", "content": question.text}],
            max_tokens=MAX_TOKENS, stream=True, stream_options={"include_usage": True},
        )
    except litellm.exceptions.BadRequestError:
        raise HTTPException(400, "the model rejected this input, it may be too long")
    except Exception as e:
        raise HTTPException(503, f"model unavailable: {type(e).__name__}")


@app.post("/chat", response_class=EventSourceResponse)
async def chat(opened=Depends(open_stream)):
    start, stream = opened
    first, usage, reason, outcome = None, None, None, "client_left"
    try:
        async for chunk in stream:
            usage = getattr(chunk, "usage", None) or usage
            for choice in chunk.choices:  # the last chunk carries usage and no choices
                reason = choice.finish_reason or reason
                if choice.delta.content:
                    first = first or time.perf_counter() - start
                    yield ServerSentEvent(event="text", data=choice.delta.content)
            if time.perf_counter() - start > DEADLINE:
                outcome = "deadline"
                break
        else:
            outcome = "cut_off" if reason == "length" else "ok"
        yield ServerSentEvent(event="done", data=outcome)
    except Exception as e:  # the 200 has been sent, so the error travels as an event
        outcome = type(e).__name__
        yield ServerSentEvent(event="error", data=outcome)
    finally:  # runs when the client hangs up too; never logs the user's text
        print(json.dumps({
            "event": "chat", "model": MODEL, "outcome": outcome,
            "tokens_in": usage and usage.prompt_tokens,
            "tokens_out": usage and usage.completion_tokens,
            "first_s": first and round(first, 2),
            "total_s": round(time.perf_counter() - start, 2),
        }), flush=True)


@app.get("/health")
async def health():
    if not LOCAL:
        return {"ok": True, "model": MODEL}
    try:
        installed = await ollama_model("/api/tags")
        loaded = await ollama_model("/api/ps")
    except httpx.HTTPError as e:
        raise HTTPException(503, f"no model server: {type(e).__name__}")
    if not installed:
        raise HTTPException(503, f"{MODEL} is not installed")
    return {"ok": True, "model": MODEL, "digest": installed["digest"][:12],
            "loaded": bool(loaded), "window": loaded and loaded["context_length"]}
