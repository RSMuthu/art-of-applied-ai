"""What's running? The name of the model and the git commit don't tell you."""

import hashlib
import json
import os
from collections import Counter

import desk
import httpx

OLLAMA = os.getenv("OLLAMA_API_BASE", "http://localhost:11434")


def weights(model):
    """The fingerprint of the file behind a name. A provider gives you a dated name."""
    names = httpx.get(f"{OLLAMA}/api/tags", timeout=30).json()["models"]
    name = model.split("/")[-1]
    return next(m["digest"] for m in names if m["name"] in (name, f"{name}:latest"))


def version(prompt, digest):
    """One short name for everything that decides about the answer."""
    parts = [prompt["system"], prompt.get("examples"), prompt.get("temperature"),
             prompt.get("max_tokens"), digest]
    return hashlib.sha256(json.dumps(parts).encode()).hexdigest()[:8]


def answers(prompt, ticket, times=10):
    messages = desk.triage.render(prompt, ticket)
    for _ in range(times):
        reply = desk.litellm.completion(
            model=desk.MODEL, messages=messages, max_tokens=60, timeout=60,
            temperature=prompt["temperature"])
        found = json.loads(desk.triage.last_json(reply.choices[0].message.content))
        yield f"{found['category']}, {found['urgency']}"


if __name__ == "__main__":
    prompt, digest = desk.triage.load_prompt("v1"), weights(desk.MODEL)
    text = prompt["system"].replace("Judge urgency", "Rate urgency")
    word = prompt | {"system": text}
    warm = prompt | {"temperature": 0.8}
    other = weights("mistral")
    print(f"{'what we changed':38} version   does git see it?")
    print(f"{'nothing':38} {version(prompt, digest)}")
    print(f"{'one word in the prompt':38} {version(word, digest)}  yes")
    print(f"{'temperature 0.8, in the settings page':38} {version(warm, digest)}  no")
    print(f"{'the file behind the name of the model':38} {version(prompt, other)}  no")
    ticket = desk.TICKETS[int(os.getenv("TICKET", "14"))]
    print(f"\n{ticket['id']}: {ticket['text']}")
    print(f"a person says: {ticket['category']}, {ticket['urgency']}")
    for name, p in (("temperature 0", prompt), ("temperature 0.8", warm)):
        print(f"\n{name}, ten times")
        for text, n in Counter(answers(p, ticket["text"])).most_common():
            print(f"  {n:2} x {text}")
