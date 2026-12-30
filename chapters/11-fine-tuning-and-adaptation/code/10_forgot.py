"""It's good at tickets now. What has it forgotten?"""

import json
import random
import re

from mlx_lm import load
from small import DATA, EXAM, SMALL, ask_all, only, score, tune, tuned

BASICS = [  # a question, and a word that has to be in the answer
    ("What's the capital of France?", "paris"),
    ("What's 17 plus 25?", "42"),
    ("Translate into Spanish: Good morning!", "buen"),
    ("Which planet is the largest in our solar system?", "jupiter"),
    ("What's the opposite of cold?", "hot|warm"),
    ("Write a short thank-you note to a client who paid early.", "thank"),
    ("Who wrote Romeo and Juliet?", "shakespeare"),
    ("How many days does a leap year have?", "366"),
    ("Name a fruit that's yellow.", "banana"),
    ("Spell the word 'invoice' backwards, or say what an invoice is.", "invoice"),
    ("Write one sentence about the sea.", "sea"),
    ("Which language do people speak in Brazil?", "portuguese"),
]
ABOUT = ("rain", "bicycles", "bread", "the moon", "taxes", "coffee", "sleep", "chess",
         "bees", "the Alps", "music", "glass", "maps", "salt", "tea")
LONG = ("Explain {} in two sentences.", "Write a short poem on {}.",
        "Give me three facts on {}.")
SHORT = ("What is {}?", "Why do people like {}?", "What do you need for {}?",
         "How would you explain {}?", "Where can I find out more on {}?")


def basics(model):
    replies = ask_all(*model, [only(q) for q, _ in BASICS], 80)[0]
    good = sum(re.search(word, reply.lower()) is not None
               for (_, word), reply in zip(BASICS, replies))
    return good, replies


def report(name, model):
    tickets = score(ask_all(*model, [only(t["text"]) for t in EXAM])[0])
    good, replies = basics(model)
    print(f"{name:26} {tickets:3} of {len(EXAM)} {good:6} of {len(BASICS)}   "
          f"{' '.join(replies[0].split())[:34]}", flush=True)


if __name__ == "__main__":
    print(f"{'':26} tickets   basics     capital of France?")
    old = load(SMALL)
    report("before", old)
    report("only tickets", tuned("triage"))
    tickets = (DATA / "more.jsonl").read_text().splitlines()
    for name, asks in (("and 45 everyday requests", LONG),
                       ("and 75 short questions", LONG + SHORT)):
        extra = [ask.format(about) for ask in asks for about in ABOUT]
        answers = ask_all(*old, [only(q) for q in extra], 100)[0]  # in its own words
        mixed = tickets + [json.dumps({"messages": only(q) + [
            {"role": "assistant", "content": a}]}) for q, a in zip(extra, answers)]
        random.Random(4).shuffle(mixed)
        (DATA / "mixed.jsonl").write_text("\n".join(mixed) + "\n")
        tune("mixed", "mixed.jsonl")
        report(name, tuned("mixed"))
    (DATA / "mixed.jsonl").unlink()
