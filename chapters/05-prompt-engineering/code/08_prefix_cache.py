"""Prefix caching: the same prompt is cheaper the second time, unless its start changes.

Calls Ollama directly because LiteLLM doesn't pass through prompt_eval_duration.
"""

import datetime
import os

import httpx

from evalkit import STRUCTURED, load, messages

OLLAMA = os.getenv("OLLAMA_API_BASE", "http://localhost:11434")
MODEL = os.getenv("COURSE_MODEL", "ollama_chat/llama3.1:8b").split("/", 1)[1]
EXAMPLES, tickets = load("examples"), load()[:12]


def prefill_ms(system, text):
    r = httpx.post(f"{OLLAMA}/api/chat", timeout=300, json={
        "model": MODEL, "stream": False,
        "options": {"temperature": 0, "num_predict": 1},
        "messages": messages(system, text, EXAMPLES),
    }).json()
    return r["prompt_eval_count"], r["prompt_eval_duration"] / 1e6


prefill_ms(STRUCTURED, "warm-up")  # load the model so load time isn't counted
for label, system_for in [
    ("stable prefix", lambda: STRUCTURED),
    ("timestamp first",
     lambda: f"Current time: {datetime.datetime.now().isoformat()}\n\n{STRUCTURED}"),
]:
    runs = [prefill_ms(system_for(), t["text"]) for t in tickets]
    tokens = sum(n for n, _ in runs) / len(runs)
    ms = sum(m for _, m in runs) / len(runs)
    print(f"{label:<16} {tokens:4.0f} prompt tokens   prefill {ms:6.1f} ms per call")
