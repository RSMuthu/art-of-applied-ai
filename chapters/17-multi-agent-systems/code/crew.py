"""What the snippets share: twelve documents, and a model with a meter."""

import os
import re
import time
from pathlib import Path

import litellm

MODEL = os.getenv("COURSE_MODEL", "ollama_chat/llama3.1:8b")
FOLDER = Path(__file__).parents[1] / "project" / "documents"
DOCS = {path.name: path.read_text() for path in sorted(FOLDER.glob("*.md"))}
meter = []  # one line for each call: who, tokens in, tokens out, seconds

QUESTIONS = {  # the area, the question, and what has to be in the answer
    1: ("money", "How much were the sales in 2025?", r"3,102,000|3\.1"),
    2: ("money", "Which share of the sales comes from the largest customer?", r"\b46"),
    3: ("money", "How fast must the bank loan be paid back after a sale of the "
        "company?", r"\b60\b"),
    4: ("law", "With how much notice can Velocargo end its contract after a sale "
        "of the company?", r"(three|3).months?"),
    5: ("law", "How much money does the injured customer ask for?", r"310"),
    6: ("law", "Who owns the patent of the folding hitch?", r"liis"),
    7: ("people", "How many people work at the company?", r"\b19\b|nineteen"),
    8: ("people", "How many welders can retire this year?", r"\b(three|3)\b"),
    9: ("people", "What's wrong with the model Kaja from spring 2025?", r"rust"),
    10: ("people", "How much would it cost to call these trailers back?", r"75,000"),
}


def chat(who, messages, words=600, temperature=0, **more):
    start = time.perf_counter()
    if MODEL.startswith("ollama"):
        more["num_ctx"] = 8192
    reply = litellm.completion(model=MODEL, messages=messages, max_tokens=words,
                               temperature=temperature, timeout=300, **more)
    meter.append((who, reply.usage.prompt_tokens, reply.usage.completion_tokens,
                  time.perf_counter() - start))
    return reply.choices[0].message


def ask(who, prompt, form=None, **more):
    """One question. With a form, the answer comes back as an object."""
    text = chat(who, [{"role": "user", "content": prompt}], response_format=form,
                **more).content
    return form.model_validate_json(text) if form else text


def tokens(who=""):
    return sum(i + o for name, i, o, _ in meter if name.startswith(who))


def seconds(who=""):
    return sum(s for name, _, _, s in meter if name.startswith(who))


def right(text, numbers=QUESTIONS):
    """The numbers of the questions that got the right answer, one line for each."""
    lines = dict(re.findall(r"^\W*[QA](\d+)[.:)\s]+(.*)$", text, re.M))
    return [n for n in numbers
            if re.search(QUESTIONS[n][2], lines.get(str(n), ""), re.I)]


def questions(area=""):
    return "\n".join(f"Q{n}: {q}" for n, (a, q, _) in QUESTIONS.items()
                     if a.startswith(area))
