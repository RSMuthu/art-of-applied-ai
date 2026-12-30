"""Five loops and five reasons to stop. The model is a stand-in, so it costs nothing."""

from itertools import count, cycle


def loop(attempts, rounds=8, tokens=20_000, patience=3):
    """Each attempt brings the checks that still fail, and what it cost."""
    best, stuck, spent = None, 0, 0
    for n, (failures, cost) in enumerate(attempts, 1):
        spent += cost
        if not failures:
            return n, spent, "done: every check passes"
        if best is None or len(failures) < best:
            best, stuck = len(failures), 0
        else:
            stuck += 1
        if stuck == patience:
            return n, spent, f"no progress for {patience} rounds"
        if spent >= tokens:
            return n, spent, "the budget is used up"
        if n == rounds:
            return n, spent, "too many rounds"


LOOPS = {
    "repairs one check at a time": ((["bug"] * n, 1200) for n in (4, 3, 1, 0)),
    "makes the same mistake again": ((["bug"] * 3, 1200) for _ in count()),
    "repairs A and breaks B": (([bug], 1200) for bug in cycle("AB")),
    "gets better, but slowly": ((["bug"] * (40 - n), 1200) for n in count()),
    "thinks for a very long time": ((["bug"] * (9 - n), 7500) for n in count()),
}

if __name__ == "__main__":
    print(f"{'a loop that ...':31} rounds   tokens   and then")
    for name, attempts in LOOPS.items():
        n, spent, reason = loop(attempts)
        print(f"{name:31} {n:6} {spent:8,}   {reason}")
