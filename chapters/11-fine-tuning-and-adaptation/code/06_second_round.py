"""The exam says no. So we compare our exercises with real tickets, and write others."""

import importlib
import json
import random
import re
from statistics import median

from small import (DATA, EXAM, MODEL, RIGHT, ask_all, core, only, rows, score, tune,
                   tuned)

make = importlib.import_module("02_make_data")
clean = importlib.import_module("03_clean_data")


def ten(category, urgency, dice):
    """Ten at once. So the teacher sees what it has written, and writes others."""
    about, topics = make.ABOUT[category]
    one, two = dice.sample(make.SOUND, 2)
    reply = core.litellm.completion(
        model=MODEL, temperature=1, max_tokens=500, timeout=300,
        seed=dice.randrange(10**6), messages=[{"role": "user", "content":
            "Write 10 messages to the support of Tallybook, an invoicing app for "
            "small businesses. They come from 10 different customers.\nAll of them "
            f"are about {about}, for example {', '.join(dice.sample(topics, 3))}.\n"
            f"How urgent: {make.URGENT[urgency]}.\nPeople write short, 6 to 25 "
            "words, and each in their own way: a plain question, a complaint, one line "
            "in small letters, a few words of praise first.\n"
            "Our customers sound like this:\n"
            f"- {one}\n- {two}\n\nOne message on each line, without numbers, names or "
            "greetings. Nothing else."}])
    for line in reply.choices[0].message.content.splitlines():
        if text := re.sub(r'^\s*(\d+[.)]|[-*•])?[\s"]*', "", line).rstrip('" '):
            yield {"text": text, "category": category, "urgency": urgency}


def report(name, replies):
    pairs = [(a.split(), b.split()) for a, b in zip(replies, RIGHT)]
    print(f"{name:26} {score(replies):4} {sum(a[:1] == b[:1] for a, b in pairs):12} "
          f"{sum(a[1:] == b[1:] for a, b in pairs):11}", flush=True)


if __name__ == "__main__":
    dice, kept = random.Random(12), []
    new = [row for _ in range(5) for c in make.ABOUT for u in make.URGENT
           if (c, u) not in make.NEVER for row in ten(c, u, dice)]
    for name, some in (("real tickets", EXAM), ("our first ones", rows(
            DATA / "raw.jsonl")), ("the new ones", new)):
        print(f"{name}: {median(len(t['text'].split()) for t in some):.0f} words")
    print("three of them:", *(r["text"] for r in dice.sample(new, 3)), sep="\n  ")
    for row in new:
        if not (clean.problem(row, kept) or clean.doubt(row)):
            kept.append(row)
    lines = (DATA / "train.jsonl").read_text().splitlines()
    print(f"\n{len(new)} new ones, {len(kept)} stay, and {len(lines)} from the first")
    lines += map(clean.chat, kept)
    dice.shuffle(lines)
    (DATA / "more.jsonl").write_text("\n".join(lines) + "\n")
    tune("triage", "more.jsonl")
    print(f"\n{'':26} both right   category   urgency")
    for name, adapter in (("first round", "first"), ("second round", "triage")):
        report(name, ask_all(*tuned(adapter), [only(t["text"]) for t in EXAM])[0])
    labels = [core.classify(t["text"], "v1") for t in EXAM]
    report("8B, with the long prompt", [f"{x.category} {x.urgency}" for x in labels])
