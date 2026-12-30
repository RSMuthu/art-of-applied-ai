"""The same answer twice: once in one piece, once as it is written."""

import os
import time
from statistics import median

# Skip LiteLLM's price-list download at import.
os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
import litellm  # noqa: E402

MODEL = os.getenv("COURSE_MODEL", "ollama_chat/llama3.1:8b")
OLLAMA_ONLY = {"num_ctx": 8192} if MODEL.startswith("ollama") else {}
PROMPT = "Explain to a freelancer how to chase a late invoice. About 150 words."


def ask(**settings):
    messages = [{"role": "user", "content": PROMPT}]
    return litellm.completion(
        model=MODEL, messages=messages, temperature=0, **OLLAMA_ONLY, **settings
    )


ask(max_tokens=1)  # load the model before timing anything
whole_s, first_s, last_s = [], [], []
for _ in range(3):  # a laptop does other work too, so take the median of three
    start = time.perf_counter()
    whole = ask().choices[0].message.content
    whole_s.append(time.perf_counter() - start)

    start, pieces = time.perf_counter(), []
    for chunk in ask(stream=True):
        if text := chunk.choices[0].delta.content:
            if not pieces:
                first_s.append(time.perf_counter() - start)
            pieces.append(text)
    last_s.append(time.perf_counter() - start)

print(f"one piece: first word after {median(whole_s):.2f}s")
print(f"streamed:  first word after {median(first_s):.2f}s, "
      f"last word after {median(last_s):.2f}s, {len(pieces)} pieces")
print("same text:", "".join(pieces) == whole)
print("\n" + whole[:160] + "...")
