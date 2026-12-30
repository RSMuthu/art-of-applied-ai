"""Wrap every call in a meter that logs tokens, seconds and what a hosted call costs."""

import json
import os
import time

# Skip LiteLLM's price-list download at import.
os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
import litellm  # noqa: E402

MODEL = os.getenv("COURSE_MODEL", "ollama_chat/llama3.1:8b")
OLLAMA_ONLY = {"num_ctx": 8192} if MODEL.startswith("ollama") else {}
# Dollars per million tokens in and out: Claude Haiku 5.5, December 2026.
PRICE_IN, PRICE_OUT = 0.10, 0.50


def metered(name, prompt, **settings):
    start, first, text = time.perf_counter(), None, ""
    for chunk in litellm.completion(
        model=MODEL, messages=[{"role": "user", "content": prompt}], stream=True,
        stream_options={"include_usage": True}, **OLLAMA_ONLY, **settings
    ):
        if usage := getattr(chunk, "usage", None):
            tokens_in, tokens_out = usage.prompt_tokens, usage.completion_tokens
        if chunk.choices and (piece := chunk.choices[0].delta.content):
            first = first or time.perf_counter() - start
            text += piece
    print(json.dumps({
        "call": name,
        "in": tokens_in,
        "out": tokens_out,
        "first_s": round(first, 2),
        "total_s": round(time.perf_counter() - start, 2),
        "usd_per_1k": round(  # dollars for a thousand such calls
            (tokens_in * PRICE_IN + tokens_out * PRICE_OUT) / 1000, 3),
    }))
    return text


if __name__ == "__main__":
    metered("warm-up", "hi", max_tokens=1)
    # A new number each run: Ollama skips reading a prompt it has just seen.
    lines = [f"Invoice {time.time_ns()}"]
    lines += [f"Line {i}: consulting, {i} hours at $90." for i in range(1, 251)]
    invoice = "\n".join(lines)
    metered("short", "Is an invoice a legal document? Yes or no.")
    metered("long in", f"{invoice}\n\nWhat is the hourly rate? Number only.")
    metered("long out", "Write 300 words on chasing a late invoice.")
