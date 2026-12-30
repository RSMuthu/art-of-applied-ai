"""One helper for all snippets: ask the model, as text or in a form."""

import os

os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
import litellm  # noqa: E402

MODEL = os.getenv("COURSE_MODEL", "ollama_chat/llama3.1:8b")
used = {"calls": 0, "tokens": 0}


def ask(prompt, form=None, temperature=0, words=400):
    reply = litellm.completion(
        model=MODEL, temperature=temperature, max_tokens=words, timeout=300,
        num_ctx=4096, response_format=form,
        messages=[{"role": "user", "content": prompt}])
    used["calls"] += 1
    used["tokens"] += reply.usage.total_tokens
    text = reply.choices[0].message.content
    return form.model_validate_json(text) if form else text.strip()
