"""You changed nothing, and the score drops: the name points at another model."""

import os
import sys
from pathlib import Path

import httpx

os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
import litellm  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
from cases import CASES, right  # noqa: E402

OLLAMA = os.getenv("OLLAMA_API_BASE", "http://localhost:11434")
NAME = "bakeoff-prod:latest"  # the name that your code would use


def point_to(model):
    """What a provider does when it updates a model behind the same name."""
    httpx.post(f"{OLLAMA}/api/copy", timeout=30,
               json={"source": model, "destination": NAME}).raise_for_status()


def digest():
    """The fingerprint of the weights and settings behind a name."""
    models = httpx.get(f"{OLLAMA}/api/tags", timeout=30).json()["models"]
    return next(m["digest"] for m in models if m["name"] == NAME)[:12]


def score(cases):
    good = 0
    for case in cases:
        reply = litellm.completion(
            model=f"ollama_chat/{NAME}", temperature=0, max_tokens=20, timeout=120,
            num_ctx=2048, messages=[{"role": "user", "content": case["prompt"]}])
        good += right(case, reply.choices[0].message.content)
    return good


if __name__ == "__main__":
    cases = [c for c in CASES if c["kind"] != "hard"]
    print(f"model name   {'digest':14} right")
    try:
        for model in ("llama3.1:8b", "mistral"):
            point_to(model)
            print(f"{NAME.split(':')[0]} {digest():14} {score(cases)} of {len(cases)}")
    finally:
        httpx.request("DELETE", f"{OLLAMA}/api/delete", timeout=30,
                      json={"model": NAME})
