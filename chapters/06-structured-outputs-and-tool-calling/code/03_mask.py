"""Constrained decoding by hand: cross out every token that would break the rules."""

import os

import httpx

MODEL = os.getenv("COURSE_MODEL", "ollama_chat/llama3.1:8b").split("/", 1)[-1]
OLLAMA = os.getenv("OLLAMA_API_BASE", "http://localhost:11434")
ALLOWED = ["travel", "meals", "software", "office", "other"]
RULE = f"The category is {', '.join(ALLOWED[:-1])} or {ALLOWED[-1]}."
EXPENSES = ["Team lunch", "Flowers for the reception", "Domain name", "Parking fine",
            "Office plants", "Birthday cake"]


def best_tokens(text):
    """The model's 20 favourite next tokens, best first."""
    body = {"model": MODEL, "prompt": text, "raw": True, "stream": False,
            "logprobs": True, "top_logprobs": 20,
            "options": {"num_predict": 1, "temperature": 0, "num_ctx": 4096}}
    reply = httpx.post(f"{OLLAMA}/api/generate", json=body, timeout=120)
    reply.raise_for_status()
    return [t["token"] for t in reply.json()["logprobs"][0]["top_logprobs"]]


def write(prompt, allowed=None, limit=6):
    text = ""
    while text not in (allowed or []) and limit:
        limit -= 1
        for token in best_tokens(prompt + text):
            if allowed is None or any(a.startswith(text + token) for a in allowed):
                break
        else:
            raise ValueError("no allowed token among the best 20")
        if '"' in token:
            break
        text += token
    return text


if __name__ == "__main__":
    example = '{"expense": "Taxi", "category": "travel"}'
    print("expense                      free        masked      with an example too")
    for expense in EXPENSES:
        start = f'{{"expense": "{expense}", "category": "'
        free = write(f"{RULE}\n{start}")
        masked = write(f"{RULE}\n{start}", ALLOWED)
        shown = write(f"{RULE}\n{example}\n{start}", ALLOWED)
        print(f"{expense:27}  {free:10}  {masked:10}  {shown}")
