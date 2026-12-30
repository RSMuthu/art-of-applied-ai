"""Call the model server with plain HTTP. No AI library is involved."""

import os

import httpx

OLLAMA = os.getenv("OLLAMA_API_BASE", "http://localhost:11434")
MODEL = os.getenv("COURSE_MODEL", "ollama_chat/llama3.1:8b").split("/", 1)[-1]

reply = httpx.post(
    f"{OLLAMA}/api/chat",
    json={
        "model": MODEL,
        "messages": [
            {"role": "user", "content": "In one sentence, what is an invoice?"}
        ],
        "stream": False,
        "options": {"temperature": 0, "num_ctx": 8192},
    },
    timeout=120,
)
reply.raise_for_status()
body = reply.json()

print(body["message"]["content"], "\n")
for key in ("prompt_eval_count", "eval_count"):
    print(f"{key:21}{body[key]:>8} tokens")
for key in ("load_duration", "prompt_eval_duration", "eval_duration", "total_duration"):
    print(f"{key:21}{body[key] / 1e9:>8.2f} s")
print(f"{'writing speed':21}{body['eval_count'] / body['eval_duration'] * 1e9:>8.0f}"
      " tokens/s")
