"""Production problem 1: the first request after a quiet spell is the slow one."""

import os
import time

import httpx

MODEL = os.getenv("COURSE_MODEL", "ollama_chat/llama3.1:8b").split("/", 1)[-1]
server = httpx.Client(
    base_url=os.getenv("OLLAMA_API_BASE", "http://localhost:11434"), timeout=180
)


def chat(messages, **settings):
    start = time.perf_counter()
    server.post("/api/chat", json={
        "model": MODEL, "messages": messages, "stream": False,
        "options": {"num_ctx": 8192, "num_predict": 5}, **settings,
    }).raise_for_status()
    return time.perf_counter() - start


def loaded_until():
    models = server.get("/api/ps").json()["models"]
    ours = [m for m in models if m["name"].startswith(MODEL)]
    return ours[0]["expires_at"][:16] if ours else None


def unload():  # what Ollama does by itself after five idle minutes
    chat([], keep_alive=0)
    while loaded_until():
        time.sleep(0.1)


HI = [{"role": "user", "content": "Say hi."}]
unload()
print(f"first request, model unloaded: {chat(HI):.2f}s")
print(f"second request:                {chat(HI):.2f}s")
print(f"unloads at {loaded_until()}, now {time.strftime('%Y-%m-%dT%H:%M')}\n")

unload()
warm_up = chat([], keep_alive="24h")  # no messages: load only
print(f"warm-up at startup:            {warm_up:.2f}s")
print(f"first request after it:        {chat(HI, keep_alive='24h'):.2f}s")
print(f"unloads at {loaded_until()}")
chat([], keep_alive="5m")  # put the default back
