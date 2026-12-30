"""The string the model actually reads.

Renders a chat by hand in Llama 3.1's template, sends it as a raw prompt, and checks
that it costs exactly as many tokens as the server's own rendering. Ollama models only.
"""

import os

import httpx

OLLAMA = os.getenv("OLLAMA_API_BASE", "http://localhost:11434")
MODEL = os.getenv("COURSE_MODEL", "ollama_chat/llama3.1:8b").split("/", 1)[1]

system = "You label support tickets."
user = "I was charged twice this month."


def render(system, user):
    # Llama 3.1's chat template as Ollama applies it.
    # To see it: ollama show llama3.1:8b --template
    return (
        f"<|start_header_id|>system<|end_header_id|>\n\n{system}<|eot_id|>"
        f"<|start_header_id|>user<|end_header_id|>\n\n{user}<|eot_id|>"
        "<|start_header_id|>assistant<|end_header_id|>\n\n"
    )


def prompt_tokens(**body):
    body |= {
        "model": MODEL, "stream": False, "options": {"temperature": 0, "num_predict": 1}
    }
    endpoint = "chat" if "messages" in body else "generate"
    reply = httpx.post(f"{OLLAMA}/api/{endpoint}", json=body, timeout=300)
    return reply.json()["prompt_eval_count"]


chat = prompt_tokens(
    messages=[{"role": "system", "content": system}, {"role": "user", "content": user}]
)
raw = prompt_tokens(prompt=render(system, user), raw=True)
words_only = prompt_tokens(prompt=f"{system} {user}", raw=True)

print(render(system, user))
print(f"chat API, server renders the template: {chat} tokens")
print(f"our hand-rendered string, sent raw:    {raw} tokens")
print(f"the two messages with no template:     {words_only} tokens")
print(f"template overhead per call:            {chat - words_only} tokens")
