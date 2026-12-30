"""From assumptions to a bill, a size and a promise that somebody can check."""

import math
import random
import tomllib
from pathlib import Path

HERE = Path(__file__).parents[1]
DAYS, MINUTES = 30, 24 * 60


def read(name, folder=HERE):
    return tomllib.loads((folder / name).read_text())


def values(traffic):
    return {name: entry["value"] for name, entry in traffic.items()}


def bill(t, prices):
    """Dollars a month, for the small and the large model together."""
    calls = t["mails_a_day"] * DAYS * t["calls_a_mail"] * (1 + t["retries"])
    total = 0
    for size, share in (("small", 1 - t["large_model_share"]),
                        ("large", t["large_model_share"])):
        price = prices[size]
        into = (1 - t["cached_share"]) * price["input"] + (
            t["cached_share"] * price["cached"])
        total += calls * share * (t["input_tokens"] * into
                                  + t["output_tokens"] * price["output"]) / 1e6
    return total


def at_the_same_time(t):
    """Open calls in the busiest hour: how many come in, times how long one takes."""
    a_second = t["mails_a_day"] / MINUTES / 60 * t["peak_factor"] * t["calls_a_mail"]
    return a_second * (1 + t["retries"]) * t["seconds_a_call"]


def places(t, busy=0.7):
    """Above 70% the line in front of the model gets long, see 04_waiting."""
    return math.ceil(at_the_same_time(t) / busy)


def worst_guesses(traffic, prices, factor=1.5):
    """What happens to the bill if a number that nobody measured is 50% off?"""
    now = values(traffic)
    base = bill(now, prices)
    return sorted(((name, bill(now | {name: now[name] * factor}, prices) / base - 1)
                   for name, entry in traffic.items() if entry["source"] == "guess"),
                  key=lambda g: -abs(g[1]))


def good(row, rule):
    value = row[rule["field"]]
    return value <= rule["at_most"] if "at_most" in rule else bool(value)


def budgets(rows, slo):
    """For each promise: the share that was good, and what's left of the budget."""
    sheet = {}
    for name, rule in slo.items():
        judged = [good(row, rule) for row in rows if row.get(rule["field"]) is not None]
        bad, allowed = judged.count(False), (1 - rule["target"]) * len(judged)
        sheet[name] = {"judged": len(judged), "good": 1 - bad / len(judged),
                       "target": rule["target"], "left": 1 - bad / allowed}
    return sheet


def four_weeks(seed=24, mails=5_000):
    """Invented rows, as the log would have them. People read 1 of 25 answers."""
    dice = random.Random(seed)
    for _ in range(mails):
        answered = dice.random() < 0.997
        yield {"answered": answered,
               "seconds": dice.lognormvariate(3.0, 0.6) if answered else None,
               "right": dice.random() < 0.92
               if answered and dice.random() < 0.04 else None}
