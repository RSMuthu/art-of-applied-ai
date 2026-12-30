"""Every few minutes: is the new version worse? Then take it back, and say so."""

import os
from math import comb

from triage_ops import release
from triage_ops.store import Store

PRICE_IN, PRICE_OUT = (float(os.getenv(k, d)) / 1e6 for k, d in
                       (("DOLLARS_IN", "3"), ("DOLLARS_OUT", "15")))
SURE = 0.01


def luck(old, n_old, new, n_new):
    """If both are equally good, how often do we see a gap like this? (Fisher's test)"""
    wrong = old + new
    ways = sum(comb(n_new, k) * comb(n_old, wrong - k)
               for k in range(new, min(n_new, wrong) + 1))
    return ways / comb(n_old + n_new, wrong)


def look(store):
    now = release.load()
    if not now["canary"]:
        return "no canary is running"
    seen = store.versions(now["since"])
    n_old, old = seen.get(now["stable"], (0, 0))
    n_new, new = seen.get(now["canary"], (0, 0))
    line = (f"{now['stable']}: {old} of {n_old} corrected, "
            f"{now['canary']}: {new} of {n_new}")
    if n_old and n_new and luck(old, n_old, new, n_new) < SURE:
        release.change("watch", line, canary=None, percent=0)
        return f"{line}. Took {now['canary']} back"
    return f"{line}. Not sure yet"


def report(store, since=0):
    return {"release": release.load(), "versions": store.versions(since),
            "dollars": {c: round(a * PRICE_IN + b * PRICE_OUT, 4)
                        for c, (a, b) in store.tokens(since).items()}}


if __name__ == "__main__":
    print(look(Store(os.getenv("TRIAGE_DB", "triage.db"))))
