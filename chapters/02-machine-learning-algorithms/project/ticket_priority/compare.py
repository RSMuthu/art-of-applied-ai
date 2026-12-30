"""Classifier, LLM and both together, on the same test messages.

    uv run python -m ticket_priority.compare --n 200
"""

import argparse
import random
import time

import numpy as np

from ticket_priority.core import ask_classifier, ask_llm, train
from ticket_priority.data import load

PRICE_IN, PRICE_OUT = 0.10, 0.50  # example dollars per million tokens, as in chapter 1
SURE = 0.8  # below this, the classifier hands the message to the LLM


def timed(ask, texts):
    """Three columns: the answers, what came with them, and the milliseconds."""
    rows = []
    for text in texts:
        start = time.perf_counter()
        answer, extra = ask(text)
        rows.append((answer, extra, (time.perf_counter() - start) * 1000))
    return [np.array(column, dtype=object) for column in zip(*rows)]


def report(name, answers, truth, ms, dollars):
    called = answers == "high"
    found = np.mean(called[truth == "high"])
    needed = np.mean(truth[called] == "high")
    print(f"{name:11} {np.mean(answers == truth):5.1%}  {found:10.0%}  {needed:11.0%}  "
          f"{np.percentile(ms.astype(float), 95):7.1f}  ${dollars:.4f}")


def together(guess, sure, answer):
    """The LLM's word where the classifier is unsure and the LLM gave a valid one."""
    ask = sure < SURE
    return np.where(ask & (answer != None), answer, guess), ask  # noqa: E711


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=1000, help="test messages to use")
    texts, truth = map(np.array, zip(*load("test")[: ap.parse_args().n]))
    rows = load("train")
    start = time.perf_counter()
    model = train(*zip(*rows))
    trained = time.perf_counter() - start

    guess, sure, fast = timed(lambda t: ask_classifier(model, t), texts)
    ask_llm(texts[0])  # load the model first, so message one isn't charged for it
    answer, usage, slow = timed(ask_llm, texts)
    price = np.array([u.prompt_tokens * PRICE_IN + u.completion_tokens * PRICE_OUT
                      for u in usage]) / 1000  # dollars per 1,000 messages like this
    both, ask = together(guess, sure, answer)

    print(f"{len(texts)} messages, {np.mean(truth == 'high'):.0%} of them high; "
          f"classifier trained on {len(rows):,} in {trained:.1f} s")
    print(f"{'':11} right  high found  high needed   p95 ms  $/1,000")
    report("classifier", guess, truth, fast, 0)
    report("LLM", answer, truth, slow, price.mean())
    report("both", both, truth, fast + slow * ask, (price * ask).mean())
    print(f"replies that were no priority: {np.sum(answer == None)}")  # noqa: E711
    print(f"unsure about {ask.sum()} messages: there the classifier was right "
          f"{np.mean(guess[ask] == truth[ask]):.0%} of the time, "
          f"the LLM {np.mean(answer[ask] == truth[ask]):.0%}\n")

    print("labelled  classifier   both  sent to LLM   (average of 5 random picks)")
    for n in (50, 100, 200, 500, 1000, 2000, 5000):
        results = []
        for seed in range(5):
            few = train(*zip(*random.Random(seed).sample(rows, n)))
            chances = few.predict_proba(texts)
            guess, sure = few.classes_[chances.argmax(axis=1)], chances.max(axis=1)
            both, ask = together(guess, sure, answer)
            results.append(
                (np.mean(guess == truth), np.mean(both == truth), ask.mean()))
        alone, helped, sent = np.mean(results, axis=0)
        print(f"{n:8,}  {alone:10.1%}  {helped:5.1%}  {sent:11.0%}")


if __name__ == "__main__":
    main()
