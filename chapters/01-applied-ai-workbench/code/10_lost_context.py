"""Production problem 2: a prompt longer than the window loses text without an error."""

import os

# Skip LiteLLM's price-list download at import.
os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
import litellm  # noqa: E402

litellm.suppress_debug_info = True
MODEL = os.getenv("COURSE_MODEL", "ollama_chat/llama3.1:8b")

clauses = ["Clause 1. The client pays each invoice within 45 days."]
clauses += [
    f"Clause {n}. The supplier keeps records of task {n} and shares them on request."
    for n in range(2, 250)
]
QUESTION = "Within how many days does the client pay an invoice? Quote the clause."
prompt = "\n".join(clauses) + "\n\n" + QUESTION


def ask(window, **settings):
    r = litellm.completion(
        model=MODEL, messages=[{"role": "user", "content": prompt}],
        temperature=0, max_tokens=60, num_ctx=window, **settings,
    )
    return r.usage.prompt_tokens, r.choices[0].message.content


for window in (8192, 2048):
    tokens, answer = ask(window)
    print(f"window {window}: the model read {tokens:,} tokens\n  {answer}\n")

try:
    ask(2048, extra_body={"truncate": False})
except litellm.exceptions.BadRequestError as e:
    print(f"window 2048, truncate off:\n  {str(e).split('error":"')[-1][:-2]}")
