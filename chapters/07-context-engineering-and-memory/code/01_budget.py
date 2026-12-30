"""A context builder: every part has a place, a limit, and a rule for cuts."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from conversation import TURNS  # noqa: E402

WINDOW, ANSWER = 800, 200  # small on purpose, so that something has to go


def size(text):
    # ponytail: 4 characters a token, right for English prose. Use the model's own
    # count (prompt_eval_count) for other languages, code and ids.
    return len(text) // 4 + 1


def fit(items, limit, keep_last=False):
    """As many whole items as fit. History keeps the newest, a ranked list the best."""
    kept, used = [], 0
    for item in reversed(items) if keep_last else items:
        if used + size(item) > limit:
            break
        kept.append(item)
        used += size(item)
    return kept[::-1] if keep_last else kept


def build(instructions, facts, documents, history, question):
    must = size(instructions) + size(question)
    room = WINDOW - ANSWER - must
    if room < 0:
        raise ValueError(f"instructions and question need {must} tokens")
    window = {"instructions": [instructions]}
    for name, items, limit in (("facts", facts, 150), ("documents", documents, 400),
                               ("history", history, room)):  # whatever is left
        window[name] = fit(items, min(limit, room), keep_last=name == "history")
        room -= sum(map(size, window[name]))
    return {**window, "question": [question]}


if __name__ == "__main__":
    asked = {
        "instructions": "You are an invoicing assistant. Answer in one short sentence.",
        "facts": ["Name: Priya", "City: Leeds", "Payment terms: 14 days",
                  "Reminders: by email only"],
        "documents": [f"Reminder policy, part {n}. " + "Wait, then write again. " * 25
                      for n in range(1, 5)],
        "history": [f"User: {u}\nAssistant: {a}" for u, a in TURNS],
        "question": "Which clients are late?"}
    window = build(**asked)
    print("slot           asked        got          tokens")
    for slot, parts in window.items():
        whole = asked[slot] if isinstance(asked[slot], list) else [asked[slot]]
        print(f"{slot:13} {len(whole):3} parts   {len(parts):3} parts   "
              f"{sum(map(size, parts)):6}")
    total = sum(size(x) for parts in window.values() for x in parts)
    print(f"{'answer':13} {'reserved':>20}   {ANSWER:10}")
    print(f"{'together':13} {f'of {WINDOW}':>20}   {total + ANSWER:10}")
    oldest = (window["history"] or ["none"])[0]
    print("oldest turn that's left:", oldest.split("\n")[0])
