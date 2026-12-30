"""uv run python -m until_green FOLDER"""

import os
import sys

os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
import litellm  # noqa: E402

from until_green.loop import until_green  # noqa: E402

MODEL = os.getenv("COURSE_MODEL", "ollama_chat/llama3.1:8b")


def ask(prompt):
    reply = litellm.completion(
        model=MODEL, temperature=0, max_tokens=700, timeout=300, num_ctx=8192,
        messages=[{"role": "user", "content": prompt}])
    return reply.choices[0].message.content, reply.usage.total_tokens


if __name__ == "__main__":
    if len(sys.argv) != 2 or not os.path.isdir(sys.argv[1]):
        sys.exit(__doc__)
    reason = until_green(sys.argv[1], ask)
    print(reason)
    sys.exit(reason != "green")
