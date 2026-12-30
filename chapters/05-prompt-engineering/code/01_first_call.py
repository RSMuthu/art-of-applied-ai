"""One call to a local model, with the meter running: tokens in, tokens out, seconds."""

import os
import time

# Skip LiteLLM's price-list download at import.
os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
import litellm  # noqa: E402

MODEL = os.getenv("COURSE_MODEL", "ollama_chat/llama3.1:8b")

start = time.perf_counter()
response = litellm.completion(
    model=MODEL,
    messages=[
        {"role": "system", "content": "You answer in one sentence."},
        {"role": "user", "content": "What does a support ticket triage system do?"},
    ],
    temperature=0,
)
seconds = time.perf_counter() - start

print(response.choices[0].message.content)
usage = response.usage
print(
    f"\n{MODEL}: {usage.prompt_tokens} prompt tokens, "
    f"{usage.completion_tokens} completion tokens, {seconds:.2f}s"
)
