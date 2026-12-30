"""How fast can a model write, and what does that cost? The memory decides it."""

import os

import httpx

OLLAMA = os.getenv("OLLAMA_API_BASE", "http://localhost:11434")
MODEL = os.getenv("COURSE_MODEL", "ollama_chat/llama3.1:8b").split("/", 1)[-1]
MACHINES = {  # gigabytes that the memory can hand over in a second
    "a laptop, Apple M1 Pro": 200, "a laptop, Apple M1 Max": 400,
    "a server GPU, NVIDIA H100": 3350}
SIZES = {"16 bits": 16.1, "8 bits": 8.5, "4 bits": 4.9}  # Llama 3.1 8B, in gigabytes
HOUR = 4.39  # dollars for one H100, Runpod, December 2026
CROWD = 5104  # tokens a second for many people at once, Red Hat, October 2025


def measured():
    """Tokens a second, on this computer. The reading of the prompt doesn't count."""
    body = {"model": MODEL, "prompt": "Tell me about bicycles.", "stream": False,
            "options": {"num_predict": 200, "temperature": 0, "num_ctx": 8192}}
    reply = httpx.post(f"{OLLAMA}/api/generate", json=body, timeout=300)
    reply.raise_for_status()
    return reply.json()["eval_count"] / reply.json()["eval_duration"] * 1e9


if __name__ == "__main__":
    print("for one token, the computer reads all the weights once. So at most:")
    print(f"{'':28}" + "".join(f"{name:>10}" for name in SIZES))
    for name, speed in MACHINES.items():
        print(f"{name:28}" + "".join(f"{speed / size:8.0f}/s"
                                     for size in SIZES.values()))
    measured()  # the model is loaded now
    print(f"\nmeasured here, with 4 bits: {measured():.0f}/s")

    alone = MACHINES["a server GPU, NVIDIA H100"] / SIZES["8 bits"]
    print("\na million tokens from a rented H100, if it's busy for")
    print(f"{'':28}" + "".join(f"{share:>10.0%}" for share in (1, 0.35, 0.05)))
    for name, speed in [("one person at a time", alone),
                        ("many people at once", CROWD)]:
        print(f"{name:28}" + "".join(f"{HOUR / (speed * 3600 * share) * 1e6:8.2f} $"
                                     for share in (1, 0.35, 0.05)))
