"""Five turns of a chat in three layouts. How much can the cache keep?"""

import os
import sys
import time
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).parent))
from conversation import TURNS, messages  # noqa: E402

MODEL = os.getenv("COURSE_MODEL", "ollama_chat/llama3.1:8b").split("/", 1)[-1]
OLLAMA = os.getenv("OLLAMA_API_BASE", "http://localhost:11434")
RULES = "You are an invoicing assistant.\n" + "\n".join(
    f"Rule {n}: invoices of type {n} need approval {n % 7} and archive {n % 5}."
    for n in range(1, 61))


def read(chat):
    body = {"model": MODEL, "messages": chat, "stream": False,
            "options": {"num_predict": 1, "temperature": 0, "num_ctx": 8192}}
    reply = httpx.post(f"{OLLAMA}/api/chat", json=body, timeout=300)
    reply.raise_for_status()
    r = reply.json()
    return (r["prompt_eval_count"], r.get("prompt_eval_cached_count", 0),
            r["prompt_eval_duration"] / 1e9)


def clock_first(n, chat):
    now = f"Time: {time.time_ns()}\n"
    return [{"role": "system", "content": now + RULES}] + chat


def facts_first(n, chat):
    facts = f"\nFacts: {n} invoices written so far."
    return [{"role": "system", "content": RULES + facts}] + chat


def stable_first(n, chat):
    news = f"(It is {time.time_ns()}. {n} invoices written so far.)\n"
    last = {"role": "user", "content": news + chat[-1]["content"]}
    return [{"role": "system", "content": RULES}] + chat[:-1] + [last]


if __name__ == "__main__":
    print("layout          tokens in 5 turns   from the cache   seconds")
    for layout in (clock_first, facts_first, stable_first):
        read([{"role": "user", "content": f"{time.time_ns()}"}])  # start cold
        total = cached = seconds = 0
        for n in range(6, 11):
            chat = messages(TURNS[:n]) + [{"role": "user", "content": TURNS[n][0]}]
            a, b, c = read(layout(n, chat))
            total, cached, seconds = total + a, cached + b, seconds + c
        share = cached / total
        print(f"{layout.__name__:14} {total:18,} {share:16.0%} {seconds:10.1f}",
              flush=True)
