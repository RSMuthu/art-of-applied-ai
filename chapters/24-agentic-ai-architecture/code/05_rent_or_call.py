"""An API costs per token, a GPU costs per hour. Where do the two lines cross?"""

import tomllib
from pathlib import Path

FILE = tomllib.loads(Path(__file__).with_name("prices.toml").read_text())
MONTH = 730  # hours
SPEED = 5_104  # tokens a second, Llama 3.1 8B on one H100 SXM (Red Hat, October 2025)
BUSY = 0.35  # nobody writes mails at night, and we want no line at noon
PERSON = 3_000  # dollars a month, a quarter of somebody who looks after the servers
IN_PER_OUT = 2_400 / 180


def api(million_tokens, price):
    """Dollars a month for input and output together, half of the input cached."""
    out = million_tokens / (1 + IN_PER_OUT)
    into = million_tokens - out
    return into * (price["input"] + price["cached"]) / 2 + out * price["output"]


def rented(million_tokens, speed):
    """At least two GPUs, because one of them will be ill one day."""
    each = speed * 3600 * MONTH * BUSY / 1e6
    gpus = max(2, -(-million_tokens // each))
    return gpus * FILE["gpu"]["hour"] * MONTH + PERSON


if __name__ == "__main__":
    small, middle = FILE["models"]["small"], FILE["models"]["middle"]
    # The report doesn't say which tokens it counts: all of them, or only the output?
    all_tokens, only_output = SPEED, SPEED * (1 + IN_PER_OUT)
    print("million tokens   small API   middle API   rented, slow   rented, fast")
    for amount in (100, 1_000, 3_000, 10_000, 30_000, 100_000):
        print(f"{amount:14,}{api(amount, small):10,.0f} ${api(amount, middle):11,.0f} $"
              f"{rented(amount, all_tokens):13,.0f} $"
              f"{rented(amount, only_output):13,.0f} $")
