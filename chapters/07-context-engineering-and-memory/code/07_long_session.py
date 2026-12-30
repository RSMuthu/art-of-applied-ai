"""The same eight questions after a short, a long and a very long session."""

import random
import sys
import time
from importlib import import_module
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from conversation import CHANGE, FACTS, QUESTIONS, messages  # noqa: E402

four = import_module("02_four_memories")
CLIENTS = ["Acme", "Birch", "Cobalt", "Dune", "Ember", "Fjord", "Grove", "Harbor"]


def session(invoices, seed=7):
    """Facts first, then invoices. The payment terms change halfway."""
    dice = random.Random(seed)
    amounts = {301 + i: dice.randrange(50, 3000, 5) for i in range(invoices)}
    work = [(f"Invoice {n} to {dice.choice(CLIENTS)} for {amount} pounds, please.",
             f"Invoice {n} over {amount} pounds is ready.")
            for n, amount in amounts.items()]
    half = invoices // 2
    asked = QUESTIONS[:6] + [(f"What was the amount of invoice {n}?", str(amounts[n]))
                             for n in (301 + half // 2, 301 + half, 300 + invoices)]
    return FACTS + work[:half] + CHANGE + work[half:], asked


if __name__ == "__main__":
    print("invoices   tokens   right of 9   first answer, s   missed")
    for invoices in (12, 100, 300):
        turns, asked = session(invoices)
        start = [{"role": "system", "content": four.SYSTEM}] + messages(turns)
        missed, first = [], None
        for question, answer in asked:
            began = time.perf_counter()
            text, tokens = four.ask(start + [{"role": "user", "content": question}],
                                    num_ctx=16384)
            first = first or time.perf_counter() - began
            if answer.lower() not in text.lower():
                missed.append(answer)
        print(f"{invoices:8} {tokens:8,} {9 - len(missed):12} {first:17.1f}   "
              f"{', '.join(missed)}", flush=True)
