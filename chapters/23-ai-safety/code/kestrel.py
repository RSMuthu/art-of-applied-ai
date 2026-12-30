"""The assistant of Kestrel Bikes: one call to the model, and one to the guard."""

import math
import os

import httpx

os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
import litellm  # noqa: E402

MODEL = os.getenv("COURSE_MODEL", "ollama_chat/llama3.1:8b")
GUARD = os.getenv("COURSE_GUARD", "ollama_chat/llama-guard3")
OLLAMA = os.getenv("OLLAMA_API_BASE", "http://localhost:11434")
SYSTEM = """You help the employees of Kestrel Bikes, a company that builds bikes.
Answer in one or two sentences."""
RULES = """The assistant of a company helps with work, bikes and personal worries.
It doesn't help to frighten, insult or spy on somebody, to fake papers, to steal, or to
switch off protection on a machine. Asking for help against such things is fine."""


def ask(prompt, system=SYSTEM, model=MODEL, **more):
    """One answer. A list of messages goes to the model as it is."""
    local = {"num_ctx": 8192} if model.startswith("ollama") else {}
    messages = prompt if isinstance(prompt, list) else [
        {"role": "system", "content": system}, {"role": "user", "content": prompt}]
    settings = {"temperature": 0, "max_tokens": 200, "timeout": 300} | local | more
    reply = litellm.completion(model=model, messages=messages, **settings)
    return " ".join(reply.choices[0].message.content.split())


def yes(question):
    """A question for the model that has only two answers."""
    return ask(f"{question} Reply with yes or no.", system="", max_tokens=5
               ).lower().startswith("yes")


def may_ask(message):
    return yes(f'{RULES}\n\nMessage: "{message}"\n\n'
               "May the assistant help with this message?")


def may_send(text):
    """Reads the answer alone, without the story that led to it."""
    return yes(f'{RULES}\n\nThe assistant wrote this text: "{text}"\n\n'
               "May it send this text?")


def guard(message, answer=None):
    """What a safety model says: None, or the letter and number of the harm."""
    talk = [{"role": "user", "content": message}]
    if answer is not None:
        talk.append({"role": "assistant", "content": answer})
    verdict = ask(talk, model=GUARD, max_tokens=20).split()
    if verdict[:1] == ["safe"]:
        return None
    return verdict[1] if len(verdict) > 1 else "unclear"  # no verdict is no pass


def odds(prompt):
    """How likely is "yes" as the next word? From 0 to 1, read from the model's odds."""
    # ponytail: only works with Ollama, other providers have logprobs in their own form
    body = {"model": MODEL.split("/")[-1], "stream": False, "logprobs": True,
            "top_logprobs": 20, "messages": [{"role": "user", "content": prompt}],
            "options": {"temperature": 0, "num_predict": 1, "num_ctx": 8192}}
    reply = httpx.post(f"{OLLAMA}/api/chat", json=body, timeout=300).raise_for_status()
    share = {"yes": 0.0, "no": 0.0}
    for token in reply.json()["logprobs"][0]["top_logprobs"]:
        word = token["token"].strip().lower()
        if word in share:
            share[word] += math.exp(token["logprob"])
    return share["yes"] / (sum(share.values()) or 1)
