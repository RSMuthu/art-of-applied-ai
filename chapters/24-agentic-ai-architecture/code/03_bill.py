"""From mails per day to a monthly bill, and to the number that moves it most."""

import tomllib
from pathlib import Path

PRICES = tomllib.loads(Path(__file__).with_name("prices.toml").read_text())["models"]
TRAFFIC = {  # per day, all 40 shops together
    "mails": 12_000, "calls per mail": 3.2, "input tokens per call": 2_400,
    "of these from the cache": 0.5, "output tokens per call": 180,
    "retries": 0.04, "model": "small"}


def bill(traffic, days=30):
    """Dollars per month."""
    price = PRICES[traffic["model"]]
    calls = traffic["mails"] * traffic["calls per mail"] * (1 + traffic["retries"])
    cached = traffic["of these from the cache"]
    one = (traffic["input tokens per call"] * (1 - cached) * price["input"]
           + traffic["input tokens per call"] * cached * price["cached"]
           + traffic["output tokens per call"] * price["output"]) / 1e6
    return calls * one * days


if __name__ == "__main__":
    base = bill(TRAFFIC)
    print(f"{'':32} a month   per mail")
    for size in PRICES:
        month = bill(TRAFFIC | {"model": size})
        print(f"{size:7}{PRICES[size]['name']:22}{month:9,.0f} $"
              f"{100 * month / TRAFFIC['mails'] / 30:8.2f} cents")
    mix = {"small": 0.9, "large": 0.1}
    month = sum(share * bill(TRAFFIC | {"model": m}) for m, share in mix.items())
    print(f"{'90% small, 10% large':29}{month:9,.0f} $"
          f"{100 * month / TRAFFIC['mails'] / 30:8.2f} cents")
    print("\nwhat if one number doubles? (small model)")
    changes = {name: bill(TRAFFIC | {name: value * 2}) / base - 1
               for name, value in TRAFFIC.items() if name != "model"}
    for name, change in sorted(changes.items(), key=lambda c: -abs(c[1])):
        print(f"  {name:26}{change:+6.0%}")
