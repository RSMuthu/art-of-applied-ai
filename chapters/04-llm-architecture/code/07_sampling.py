"""Temperature and top-p by hand, on the odds a real model gives for its next token."""

import os

import httpx
import numpy as np

MODEL = os.getenv("COURSE_MODEL", "ollama_chat/llama3.1:8b").split("/", 1)[-1]
OLLAMA = os.getenv("OLLAMA_API_BASE", "http://localhost:11434")
START = "The client didn't pay the invoice because"


def next_tokens(text, count=20):
    body = {"model": MODEL, "prompt": text, "raw": True, "stream": False,
            "logprobs": True, "top_logprobs": count,
            "options": {"num_predict": 1, "temperature": 0, "num_ctx": 4096}}
    reply = httpx.post(f"{OLLAMA}/api/generate", json=body, timeout=120)
    reply.raise_for_status()
    top = reply.json()["logprobs"][0]["top_logprobs"]
    return [t["token"] for t in top], np.array([t["logprob"] for t in top])


def reshape(logprobs, temperature=1.0, top_p=1.0):
    p = np.exp((logprobs - logprobs.max()) / temperature)
    p /= p.sum()
    keep = np.cumsum(p) - p < top_p  # best first: stop once top_p is covered
    return np.where(keep, p, 0) / p[keep].sum()


if __name__ == "__main__":
    tokens, logprobs = next_tokens(START)
    print(f"{START} ...\n")
    settings = {"as is": {}, "temp 0.3": {"temperature": 0.3},
                "temp 1.5": {"temperature": 1.5}, "top-p 0.5": {"top_p": 0.5}}
    columns = [reshape(logprobs, **s) for s in settings.values()]
    print("token        " + "".join(f"{name:>10}" for name in settings))
    for i, token in enumerate(tokens[:8]):
        print(f"{token!r:13}" + "".join(f"{c[i]:10.1%}" for c in columns))
    print("other 12     " + "".join(f"{c[8:].sum():10.1%}" for c in columns))

    print("\nten draws")
    for name, chances in zip(settings, columns):
        dice = np.random.default_rng(0)
        print(f"{name:10}" + "".join(dice.choice(tokens, size=10, p=chances)))
