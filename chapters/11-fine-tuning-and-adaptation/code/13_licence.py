"""May we ship it? What do the licences of the ingredients ask for?"""

import importlib
import os
from collections import Counter

import httpx
import yaml
from huggingface_hub import try_to_load_from_cache
from small import DATA, MODEL, SMALL, rows

NAME = importlib.import_module("08_into_ollama").NAME
SERVER = os.getenv("OLLAMA_API_BASE", "http://localhost:11434")
CLAUSES = {  # words from the licence, and what they mean for us
    "at the beginning of any such ai model name": "the name has to begin with Llama",
    "prominently display “built with llama”": "say 'Built with Llama' on your page",
    "provide a copy of this agreement": "put the licence next to the model",
    "700 million monthly active users": "above 700 million users, ask Meta first",
    "acceptable use policy": "some uses are forbidden, so read the list",
}


def licences():
    show = httpx.post(f"{SERVER}/api/show", timeout=30,
                      json={"model": MODEL.split("/")[-1]}).json()
    yield "the teacher, " + MODEL.split("/")[-1], show.get("license", "")
    card = try_to_load_from_cache(SMALL, "README.md")
    front = yaml.safe_load(open(card).read().split("---")[1]) if card else {}
    yield "the pupil, " + SMALL.split("/")[-1], front.get("extra_gated_prompt", "")


if __name__ == "__main__":
    for who, text in licences():
        print(who)
        text = " ".join(text.split()).lower()
        for words, meaning in CLAUSES.items():
            print(f"  {'yes' if words in text else 'not found':10} {meaning}")
    ok = NAME.lower().startswith("llama")
    print(f"\nour model is called {NAME}: {'fine' if ok else 'not allowed'}")
    print("\nwho wrote the exercises")
    for source, n in Counter(r["source"] for r in rows(DATA / "raw.jsonl")).items():
        print(f"  {n:4} {source}")
