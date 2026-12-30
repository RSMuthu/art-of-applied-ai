"""The smallest model endpoint worth shipping: it streams, and it has limits.

Serve it yourself with: uv run fastapi dev code/06_endpoint.py
"""

import os
import time

# Skip LiteLLM's price-list download at import.
os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
import litellm  # noqa: E402
from fastapi import Depends, FastAPI, HTTPException  # noqa: E402
from fastapi.sse import EventSourceResponse  # noqa: E402
from pydantic import BaseModel, Field  # noqa: E402

MODEL = os.getenv("COURSE_MODEL", "ollama_chat/llama3.1:8b")
# Only Ollama understands these. LiteLLM would forward them to any provider.
OLLAMA_ONLY = {"num_ctx": 8192} if MODEL.startswith("ollama") else {}
DEADLINE = 20  # seconds for the whole answer

app = FastAPI()


class Question(BaseModel):
    text: str = Field(min_length=1, max_length=4000)  # cap what reaches the model


async def open_stream(question: Question):
    """Runs before the response starts, so a dead model server is still a 503."""
    start = time.perf_counter()
    try:
        return start, await litellm.acompletion(
            model=MODEL,
            messages=[{"role": "user", "content": question.text}],
            max_tokens=300,  # cap what the model can write
            timeout=10,  # longest silence between two chunks
            stream=True,
            **OLLAMA_ONLY,
        )
    except Exception as e:
        raise HTTPException(503, f"model unavailable: {type(e).__name__}")


@app.post("/chat", response_class=EventSourceResponse)
async def chat(opened=Depends(open_stream)):
    start, stream = opened
    async for chunk in stream:
        if text := chunk.choices[0].delta.content:
            yield text  # FastAPI sends it as one server-sent event
        if time.perf_counter() - start > DEADLINE:
            break


if __name__ == "__main__":  # serve it, call it once, and time each event
    import threading

    import httpx
    import uvicorn

    server = uvicorn.Server(uvicorn.Config(app, port=8001, log_level="warning"))
    threading.Thread(target=server.run, daemon=True).start()
    while not server.started:
        time.sleep(0.05)
    start = time.perf_counter()
    body = {"text": "Name three payment terms used on invoices. Be brief."}
    with httpx.stream("POST", "http://127.0.0.1:8001/chat", json=body, timeout=60) as r:
        print(r.status_code, r.headers["content-type"], "\n")
        events = [(time.perf_counter() - start, e) for e in r.iter_lines() if e]
    for seconds, event in events[:6] + events[-1:]:
        print(f"{seconds:5.2f}s  {event}")
    print(f"\n{len(events)} events")
    too_long = httpx.post("http://127.0.0.1:8001/chat", json={"text": "x" * 4001})
    print("4,001 characters:", too_long.status_code)
