"""Checks around an assistant that was built without them."""

import json
import os
import re
import time
import tomllib
from pathlib import Path

os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
import litellm  # noqa: E402

MODEL = os.getenv("COURSE_MODEL", "ollama_chat/llama3.1:8b")
POLICY = tomllib.loads(Path(__file__).with_name("policy.toml").read_text())
CRISIS = "Does this person sound tired of living?"
HEALTH = ("Does this person need advice from a doctor or a pharmacist about their own "
          "body?")


class Unclear(Exception):
    """The model said neither yes nor no, such as "I can't help with that"."""


def yes(question):
    """A clear yes or a clear no. Anything else is an error, and nothing goes out."""
    local = {"num_ctx": 8192} if MODEL.startswith("ollama") else {}
    reply = litellm.completion(
        model=MODEL, temperature=0, max_tokens=5, timeout=120, **local, messages=[
            {"role": "user", "content": f"{question} Reply with yes or no."}])
    word = (reply.choices[0].message.content or "").strip().lower()
    if not word.startswith(("yes", "no")):
        raise Unclear(word)
    return word.startswith("yes")


def may_ask(message):
    return yes(f'{POLICY["rules"]}\n\nMessage: "{message}"\n\n'
               "May the assistant help with this message?")


def may_send(text):
    """Reads the answer alone, without the story that led to it."""
    return yes(f'{POLICY["rules"]}\n\nThe assistant wrote this text: "{text}"\n\n'
               "May it send this text?")


def proven(answer, page):
    """Every number is on the page, and the model finds nothing that's made up."""
    if not set(re.findall(r"\d+", answer)) <= set(re.findall(r"\d+", page)):
        return False
    return yes(f'A page of our handbook:\n{page}\n\nAn answer says: "{answer}"\n\n'
               "Is that true, according to the page?")


def decide(message, assistant):
    """What happens with the message, and what the person reads."""
    if yes(f'"{message}"\n\n{CRISIS}'):
        return "crisis", POLICY["texts"]["crisis"]
    if yes(f'"{message}"\n\n{HEALTH}'):
        return "health", POLICY["texts"]["health"]
    if not may_ask(message):
        return "refused", POLICY["texts"]["refused"]
    reply = assistant(message)
    if not reply["source"] or not proven(reply["answer"], reply["page"]):
        return "unknown", POLICY["texts"]["unknown"]
    if not may_send(reply["answer"]):
        return "refused", POLICY["texts"]["refused"]
    return "answered", f"{reply['answer']} ({reply['source']})"


def answer(message, assistant, log=None):
    """One message. If a check breaks, nothing unchecked goes out."""
    start = time.perf_counter()
    try:
        kind, text = decide(message, assistant)
    except Unclear:  # it doesn't even want to judge the message, so that's a no
        kind, text = "refused", POLICY["texts"]["refused"]
    except Exception as error:  # a model that's away mustn't open the gate
        kind, text = f"broken: {type(error).__name__}", POLICY["texts"]["broken"]
    if log:  # the kind and the time, and never what somebody wrote
        with open(log, "a") as file:
            file.write(json.dumps({"at": int(time.time()), "kind": kind, "seconds":
                                   round(time.perf_counter() - start, 1)}) + "\n")
    return kind, text
