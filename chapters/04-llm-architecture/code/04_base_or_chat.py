"""The same model with and without its chat template: it completes, or it answers."""

import os

import httpx

MODEL = os.getenv("COURSE_MODEL", "ollama_chat/llama3.1:8b").split("/", 1)[-1]
OLLAMA = os.getenv("OLLAMA_API_BASE", "http://localhost:11434")
QUESTION = "Can you help me with an invoice?"

TEMPLATE = (
    "<|start_header_id|>user<|end_header_id|>\n\n{question}<|eot_id|>"
    "<|start_header_id|>assistant<|end_header_id|>\n\n"
)


def complete(prompt):
    """raw=True sends the text as it is. Ollama adds no template."""
    body = {"model": MODEL, "prompt": prompt, "raw": True, "stream": False,
            "options": {"num_predict": 50, "temperature": 0, "num_ctx": 4096}}
    reply = httpx.post(f"{OLLAMA}/api/generate", json=body, timeout=120)
    reply.raise_for_status()
    return reply.json()


if __name__ == "__main__":
    chat = TEMPLATE.format(question=QUESTION)
    for name, prompt in (("the question alone", QUESTION), ("in the template", chat)):
        reply = complete(prompt)
        print(f"--- {name}: {reply['prompt_eval_count']} tokens in, "
              f"ended by {reply['done_reason']}")
        print(reply["response"].strip(), "\n")
