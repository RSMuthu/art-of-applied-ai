"""The same with soup-cli: one YAML file, one command. And then the exam."""

import time
from collections import Counter

from small import EXAM, RIGHT, ask_all, curves, only, score, tune, tuned

if __name__ == "__main__":
    start = time.time()
    tune("first")
    print(f"trained in {time.time() - start:.0f} s\n")
    print("batch   surprised by the exercises   by new tickets")
    for step, exercises, new in curves():
        if new:
            print(f"{step:5} {exercises:28.2f} {new:16.2f}")
    replies, tokens = ask_all(*tuned("first"), [only(t["text"]) for t in EXAM])
    print(f"\n{score(replies)} of {len(EXAM)} right, "
          f"{tokens / len(EXAM):.0f} tokens in, for each ticket")
    print("\nhow often            it says so   and it's right")
    for word in ("high", "normal", "low", "billing", "bug", "how_to"):
        said, right = (Counter(w for r in some for w in r.split())[word]
                       for some in (replies, RIGHT))
        print(f"  {word:18} {said:10} {right:16}")
