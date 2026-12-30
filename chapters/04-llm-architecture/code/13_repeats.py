"""Problem 4: at temperature 0, an autocomplete feature repeats itself forever."""

import os
from collections import Counter

import httpx

MODEL = os.getenv("COURSE_MODEL", "ollama_chat/llama3.1:8b").split("/", 1)[-1]
OLLAMA = os.getenv("OLLAMA_API_BASE", "http://localhost:11434")
CHECKLIST = "- check the invoice\n- check the amount\n"


def complete(**options):
    options = {"temperature": 0, "num_predict": 200, "num_ctx": 4096} | options
    body = {"model": MODEL, "prompt": CHECKLIST, "raw": True, "stream": False,
            "options": options}
    reply = httpx.post(f"{OLLAMA}/api/generate", json=body, timeout=300)
    reply.raise_for_status()
    return reply.json()


def cut_loop(text, limit=2):
    """Keep lines until one of them turns up more than `limit` times."""
    seen, kept = Counter(), []
    for line in text.splitlines():
        seen[line] += 1
        if seen[line] > limit:
            break
        kept.append(line)
    return "\n".join(kept)


if __name__ == "__main__":
    print("setting               tokens  ended by  lines  different")
    for name, options in {"temperature 0": {}, "temperature 0.7": {"temperature": 0.7,
                          "seed": 1}, "repeat penalty 1.1": {"repeat_penalty": 1.1},
                          "repeat penalty 1.3": {"repeat_penalty": 1.3}}.items():
        reply = complete(**options)
        lines = reply["response"].strip().splitlines()
        print(f"{name:20} {reply['eval_count']:7}  {reply['done_reason']:8}  "
              f"{len(lines):5}  {len(set(lines)):9}")
        if not options:
            looping = reply["response"]
    print("\nthe end of the first one:")
    print("\n".join(looping.splitlines()[-7:]))
    print(f"\nafter cut_loop: {len(cut_loop(looping).splitlines())} lines")
