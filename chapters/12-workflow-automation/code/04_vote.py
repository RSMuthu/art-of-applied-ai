"""Ask the same thing five times, count the votes, and don't wait five times."""

import re
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from llm import ask  # noqa: E402

QUESTIONS = [
    ("An invoice over 800 euros, 3% off for payment within 10 days. Dated 4 May, "
     "paid on 13 May. How many euros were paid?", 776),
    ("12 frames at 180 euros, 10% off from 10 pieces on, plus 40 euros for "
     "transport. How many euros is that?", 1984),
    ("Two invoices, 450 and 380 euros, and a credit note over 95 euros. How many "
     "euros do we pay?", 735),
    ("The total with 20% VAT is 1,740 euros. How many euros is the net amount?", 1450),
    ("We paid 3 of 5 equal parts of 2,400 euros. How many euros are still open?", 960),
    ("A reminder adds 15 euros, and the second one 25 euros. The invoice was 512 "
     "euros. How many euros after the second reminder?", 552),
    ("A yearly contract over 3,600 euros, cancelled after 7 full months. How many "
     "euros do we get back?", 1500),
    ("40 lights at 29 euros. 6 were broken and go back. How many euros do we pay?",
     986),
]


def attempt(question):
    text = ask(f"{question} Calculate step by step, in short. The last line is "
               "only the result, like this: = 123.45", temperature=0.8)
    numbers = re.findall(r"\d[\d,]*(?:\.\d+)?", text.splitlines()[-1])
    return float(numbers[-1].replace(",", "")) if numbers else None


def attempts(question, count, at_once):
    with ThreadPoolExecutor(at_once) as pool:
        return list(pool.map(attempt, [question] * count))


def vote(answers):
    return Counter(answers).most_common(1)[0]  # the winner, and its votes


if __name__ == "__main__":
    single, sure = 0, Counter()
    print("right   votes for it   five attempts")
    for question, right in QUESTIONS:
        answers = attempts(question, 5, at_once=5)
        winner, votes = vote(answers)
        single += answers.count(right)
        sure["4 or 5" if votes > 3 else "fewer", winner == right] += 1
        print(f"{'yes' if winner == right else 'no':5} {votes:14}   "
              + " ".join(f"{a or 0:g}" for a in answers), flush=True)
    print(f"\none attempt: {single} of {5 * len(QUESTIONS)} right")
    print(f"the vote:    {sure['4 or 5', True] + sure['fewer', True]} of "
          f"{len(QUESTIONS)} right")
    for votes in ("4 or 5", "fewer"):
        good, bad = sure[votes, True], sure[votes, False]
        print(f"  with {votes:6} votes: {good} of {good + bad} right")
    for at_once in (1, 5):
        start = time.perf_counter()
        attempts(QUESTIONS[1][0], 5, at_once)
        print(f"five calls, {at_once} at once: {time.perf_counter() - start:.0f} s")
