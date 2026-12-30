"""Throw away the bad exercises before the small model learns from them."""

import json
import random
import re
from collections import Counter

from small import DATA, EXAM, core, only, rows


def words(text):
    return set(re.findall(r"[a-z0-9$]{3,}", text.lower()))


def alike(a, b):
    """1 if two tickets use the same words, 0 if they share none."""
    a, b = words(a), words(b)
    return len(a & b) / max(len(a | b), 1)


def problem(row, kept):
    if not 6 <= len(row["text"].split()) <= 90:
        return "too short or too long"
    if any(alike(row["text"], t["text"]) > 0.5 for t in EXAM):
        return "nearly in the exam"
    if any(alike(row["text"], other["text"]) > 0.6 for other in kept):
        return "we've got that one"


def doubt(row):
    """Somebody else reads it, and doesn't know which label we wanted."""
    try:
        second = core.classify(row["text"], "v1")
    except core.TriageError:
        return "second reader has no idea"
    if second.category != row["category"]:
        return "second reader: other category"
    if second.urgency != row["urgency"]:
        return "second reader: other urgency"


def chat(row):
    """An exercise: the ticket goes in, two words come out. No instructions."""
    answer = {"role": "assistant", "content": f"{row['category']} {row['urgency']}"}
    return json.dumps({"messages": only(row["text"]) + [answer]}, ensure_ascii=False)


if __name__ == "__main__":
    kept, gone, example = [], Counter(), {}
    for row in rows(DATA / "raw.jsonl"):
        why = problem(row, kept) or doubt(row)
        if why:
            gone[why] += 1
            wanted = f"{row['category']} {row['urgency']}"
            example.setdefault(why, f"({wanted}) {row['text']}")
        else:
            kept.append(row)
    print(f"{len(kept) + sum(gone.values())} tickets, {len(kept)} stay")
    for why, n in gone.most_common():
        print(f"\n{n:4} {why}, for example\n     {example[why]}")
    random.Random(11).shuffle(kept)
    (DATA / "train.jsonl").write_text("".join(chat(r) + "\n" for r in kept))
    print("\nwhat's left:", dict(Counter(r["category"] for r in kept)),
          dict(Counter(r["urgency"] for r in kept)))
