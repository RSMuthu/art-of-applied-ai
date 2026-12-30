"""Ask two models, and one that doesn't exist, for a number Python can work out."""

import os
import time

# Skip LiteLLM's price-list download at import.
os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
import litellm  # noqa: E402

litellm.suppress_debug_info = True  # keep the error output to our own lines
MODELS = [
    os.getenv("COURSE_MODEL", "ollama_chat/llama3.1:8b"),
    os.getenv("COURSE_MODEL_LARGE", "ollama_chat/llama3.3"),
    "ollama_chat/not-installed",
]
QUESTION = (
    "An invoice of $80 is 45 days late. The late fee is 2% of the invoice for each "
    "full 30 days. What is the fee? Reply with the amount only."
)


def late_fee(amount, days_late):
    return amount * 0.02 * (days_late // 30)


def ask(model, **settings):
    # Only Ollama understands num_ctx. LiteLLM would forward it to any provider.
    ollama_only = {"num_ctx": 4096} if model.startswith("ollama") else {}
    messages = [{"role": "user", "content": QUESTION}]
    return litellm.completion(model=model, messages=messages, temperature=0,
                              drop_params=True, **ollama_only, **settings)


if __name__ == "__main__":
    for model in MODELS:
        try:
            ask(model, max_tokens=1)  # load the model before timing it
            start = time.perf_counter()
            r = ask(model, max_tokens=80)
        except litellm.exceptions.NotFoundError as e:
            print(f"{model}: {type(e).__name__}, HTTP {e.status_code}")
            continue
        print(f"{model}: {r.choices[0].message.content} "
              f"in {time.perf_counter() - start:.2f}s")
    print(f"late_fee(80, 45): ${late_fee(80, 45):.2f}")
