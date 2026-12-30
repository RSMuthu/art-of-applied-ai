"""Load a versioned prompt, call the model it was tested with, validate, retry once."""

import json
import os
import re
import time
from pathlib import Path
from typing import Literal

# Skip LiteLLM's price-list download at import.
os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
import litellm  # noqa: E402
import yaml  # noqa: E402
from pydantic import BaseModel, ValidationError  # noqa: E402

PROMPTS = Path(__file__).parent / "prompts"
# ponytail: a heuristic, not a defence. It flags tickets for a human; the real limit
# is that the model can only ever return one of 15 label pairs.
SUSPICIOUS = re.compile(
    r"ignore (all |the )?(previous|above)|</?ticket>|^\s*system\s*:|you are now",
    re.I | re.M,
)


class Labels(BaseModel):
    category: Literal["billing", "bug", "account", "how_to", "feature_request"]
    urgency: Literal["high", "normal", "low"]


class Result(Labels):
    prompt_version: str
    model: str
    suspicious: bool
    prompt_tokens: int
    completion_tokens: int
    latency_ms: int


class TriageError(Exception):
    pass


def load_prompt(version):
    return yaml.safe_load((PROMPTS / f"{version}.yaml").read_text())


def fence(text):
    return f"<ticket>\n{text.replace('</ticket>', '</ ticket>')}\n</ticket>"


def render(prompt, text):
    msgs = [{"role": "system", "content": prompt["system"]}]
    for ex in prompt.get("examples", []):
        msgs += [
            {"role": "user", "content": fence(ex["text"])},
            {"role": "assistant", "content": json.dumps(ex["labels"])},
        ]
    return msgs + [{"role": "user", "content": fence(text)}]


def last_json(reply):
    found = re.findall(r"\{[^{}]*\}", reply)
    if not found:
        raise ValueError("no JSON object in the reply")
    return found[-1]


def classify(text, version=None):
    version = version or os.getenv("TRIAGE_PROMPT", "v1")
    prompt = load_prompt(version)
    # A prompt ships with the model it was tested on.
    model = os.getenv("TRIAGE_MODEL") or prompt["model"]
    msgs = render(prompt, text)
    tokens_in = tokens_out = 0
    start = time.perf_counter()
    for _ in range(2):  # one retry, with the validation error in the conversation
        r = litellm.completion(
            model=model, messages=msgs, temperature=prompt.get("temperature", 0),
            max_tokens=prompt.get("max_tokens", 60), timeout=30,
        )
        tokens_in += r.usage.prompt_tokens
        tokens_out += r.usage.completion_tokens
        reply = r.choices[0].message.content or ""
        try:
            labels = Labels.model_validate_json(last_json(reply))
            break
        except (ValidationError, ValueError) as e:
            fix = f"Invalid reply ({e}). Reply with the JSON object only."
            msgs = msgs + [
                {"role": "assistant", "content": reply},
                {"role": "user", "content": fix},
            ]
    else:
        raise TriageError(f"no valid labels after a retry; last reply: {reply[:200]!r}")
    return Result(
        **labels.model_dump(), prompt_version=version, model=model,
        suspicious=bool(SUSPICIOUS.search(text)),
        prompt_tokens=tokens_in, completion_tokens=tokens_out,
        latency_ms=round((time.perf_counter() - start) * 1000),
    )
