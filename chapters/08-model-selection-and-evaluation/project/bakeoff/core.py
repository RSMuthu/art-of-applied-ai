"""One eval set, many models, and a gate: uv run python -m bakeoff.core run"""

import argparse
import json
import os
import re
import sys
import time
from pathlib import Path
from typing import Literal

import httpx
import numpy as np
from pydantic import BaseModel

os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
import litellm  # noqa: E402

HERE = Path(__file__).parent
CASES = Path(os.getenv("BAKEOFF_CASES", HERE / "cases.jsonl"))
RESULTS = Path(os.getenv("BAKEOFF_RESULTS", HERE.parent / "results"))
MODELS = os.getenv(
    "BAKEOFF_MODELS", "ollama_chat/llama3.1:8b,ollama_chat/mistral:latest,"
    "ollama_chat/nemotron-3-nano:30b").split(",")
OLLAMA = os.getenv("OLLAMA_API_BASE", "http://localhost:11434")
EMBED = os.getenv("COURSE_EMBED", "ollama/nomic-embed-text")


class Case(BaseModel):
    group: str
    prompt: str
    check: Literal["label", "number", "contains"]
    answer: str | float
    labels: list[str] = []


def load(path=CASES):
    return [Case.model_validate_json(line)
            for line in Path(path).read_text().splitlines() if line.strip()]


def number(text):
    """The last number in a text. Understands 1,240.00 and 1.240,00."""
    found = re.findall(r"\d[\d.,]*\d|\d", text)
    if not found:
        return None
    last = found[-1]
    if re.search(r",\d\d$", last):
        last = last.replace(".", "").replace(",", ".")
    try:
        return float(last.replace(",", ""))
    except ValueError:  # 12.05.2026
        return None


def passes(case, reply):
    if case.check == "number":
        value = number(reply)
        return value is not None and abs(value - float(case.answer)) < 0.005
    if case.check == "label":
        named = [label for label in case.labels
                 if re.search(rf"\b{re.escape(label)}\b", reply, re.I)]
        return named == [case.answer]
    return str(case.answer).lower() in reply.lower()


def digest(model):
    """What the name points at today. Only Ollama tells us."""
    if not model.startswith("ollama"):
        return "unknown"
    tags = httpx.get(f"{OLLAMA}/api/tags", timeout=30).raise_for_status().json()
    return next((m["digest"][:12] for m in tags["models"]
                 if m["name"] == model.split("/", 1)[1]), "unknown")


def ask(model, prompt):
    reply = litellm.completion(
        model=model, temperature=0, max_tokens=1500, timeout=300, num_ctx=2048,
        messages=[{"role": "user", "content": prompt}])
    return reply.choices[0].message.content or "", reply.usage.completion_tokens


def embed(texts):
    reply = litellm.embedding(model=EMBED, timeout=120,
                              input=[f"classification: {t}" for t in texts])
    vectors = np.array([d["embedding"] for d in reply.data])
    return vectors / np.linalg.norm(vectors, axis=1, keepdims=True)


def run(model, cases):
    ask(model, "Hi")  # load the model, off the clock
    rows = []
    for case in cases:
        start = time.perf_counter()
        text, tokens = ask(model, case.prompt)
        rows.append({"prompt": case.prompt, "group": case.group, "tokens": tokens,
                     "ok": passes(case, text), "text": text,
                     "seconds": round(time.perf_counter() - start, 2)})
    return {"model": model, "digest": digest(model), "rows": rows}


def path(model, folder=None):
    return (folder or RESULTS) / (re.sub(r"[^\w.-]+", "_", model) + ".json")


def summary(result):
    """Its name, the share of right answers, and the seconds for one answer."""
    rows = result["rows"]
    return (result["model"], sum(r["ok"] for r in rows) / len(rows),
            sum(r["seconds"] for r in rows) / len(rows))


def frontier(points):
    """Points that no other one beats: at least as good, as fast, and better at one."""
    return [p for p in points if not any(
        o[1] >= p[1] and o[2] <= p[2] and o[1:] != p[1:] for o in points)]


def compare(before, after):
    """Prompts that got fixed and prompts that broke. Both runs need the same cases."""
    old, new = ({r["prompt"]: r["ok"] for r in x["rows"]} for x in (before, after))
    if old.keys() != new.keys():
        raise ValueError("The eval set has changed. Save a new baseline first.")
    return ([p for p in old if new[p] and not old[p]],
            [p for p in old if old[p] and not new[p]])


def gate(before, after, allowed=0):
    """0 if the change may ship, 1 if not."""
    fixed, broken = compare(before, after)
    if before["digest"] != after["digest"]:
        print(f"The model has changed: {before['digest']} -> {after['digest']}")
    print(f"fixed {len(fixed)}, broke {len(broken)}, allowed {allowed}")
    for prompt in broken:
        print("  broke:", prompt.splitlines()[-1][:76])
    return int(len(broken) > allowed)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="bakeoff")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("run").add_argument("models", nargs="*", default=MODELS)
    commands.add_parser("table")
    check = commands.add_parser("gate", help="compare a new run with the saved one")
    check.add_argument("model", nargs="?", default=MODELS[0])
    check.add_argument("--allowed", type=int, default=0)
    args = parser.parse_args(argv)

    if args.command == "run":
        RESULTS.mkdir(parents=True, exist_ok=True)
        for model in args.models:
            result = run(model, load())
            path(model).write_text(json.dumps(result, indent=1))
            print(f"{model:34} {summary(result)[1]:5.0%} {summary(result)[2]:6.1f} s")
    elif args.command == "table":
        points = [summary(json.loads(p.read_text())) for p in RESULTS.glob("*.json")]
        for p in sorted(points, key=lambda p: p[2]):
            mark = "on the frontier" if p in frontier(points) else ""
            print(f"{p[0]:34} {p[1]:5.0%} {p[2]:6.1f} s   {mark}")
    else:
        before = json.loads(path(args.model).read_text())
        return gate(before, run(args.model, load()), args.allowed)


if __name__ == "__main__":
    sys.exit(main())
