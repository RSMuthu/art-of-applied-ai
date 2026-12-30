"""Limits on one call, and what each one does when it is reached."""

import os
import time

# Skip LiteLLM's price-list download at import.
os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
import litellm  # noqa: E402

litellm.suppress_debug_info = True
MODEL = os.getenv("COURSE_MODEL", "ollama_chat/llama3.1:8b")
OLLAMA_ONLY = {"num_ctx": 8192} if MODEL.startswith("ollama") else {}
SHORT = "Write 300 words about late invoices."
# A new number each run: Ollama skips reading a prompt it has just seen.
LONG = f"Invoice {time.time_ns()}\n" + "Consulting, 2 hours at $90.\n" * 300 + "Total?"


def ask(prompt, **settings):
    messages = [{"role": "user", "content": prompt}]
    return litellm.completion(
        model=MODEL, messages=messages, temperature=0, **OLLAMA_ONLY, **settings
    )


def run(label, prompt, deadline=None, **settings):
    start, chunks, end = time.perf_counter(), 0, "finished"
    try:
        for chunks, _ in enumerate(ask(prompt, stream=True, **settings), 1):
            if deadline and time.perf_counter() - start > deadline:
                end = "stopped by our code"
                break
    except litellm.exceptions.Timeout:
        end = "Timeout"
    print(f"{label:24} {end}, {chunks} chunks, {time.perf_counter() - start:.1f}s")


if __name__ == "__main__":
    ask(SHORT, max_tokens=1)  # load the model before timing anything
    r = ask(SHORT, max_tokens=40)
    print(f"max_tokens=40: {r.usage.completion_tokens} tokens, "
          f"finish_reason={r.choices[0].finish_reason!r}")
    print(f"  ...{r.choices[0].message.content[-50:]!r}\n")

    run("timeout=1, short prompt", SHORT, timeout=1)
    run("timeout=1, deadline=2", SHORT, timeout=1, deadline=2)
    run("timeout=1, long prompt", LONG, timeout=1)
