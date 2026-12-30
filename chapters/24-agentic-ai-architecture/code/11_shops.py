"""Forty shops pay the same price. What does each one cost?"""

import random

PRICE = 499  # dollars a month, for every shop
CENTS = 0.43  # for one mail, 90% small and 10% large model, see 03_bill


def month(seed=11):
    """Mails for each shop. Most shops are small, some are not."""
    dice = random.Random(seed)
    shops = {f"shop {n:02}": round(dice.lognormvariate(8.6, 0.9)) for n in range(1, 41)}
    # Since the 3rd, shop 17 and a customer's "I'm on holiday" mail answer each other.
    shops["shop 17"] += 27 * 24 * 60 * 6  # every ten seconds
    return shops


def step(mails, normal=30_000):
    """Growing is fine, and we talk about it. Three times the limit is an accident."""
    if mails >= 3 * normal:
        return "stop answering, a person looks at it now"
    return "write to the shop" if mails >= normal else ""


if __name__ == "__main__":
    shops = month()
    cost = {name: mails * CENTS / 100 for name, mails in shops.items()}
    print(f"we earn {PRICE * len(shops):,} $, and the model costs "
          f"{sum(cost.values()):,.0f} $. Everything's fine, it seems.\n")
    for name in sorted(cost, key=cost.get, reverse=True)[:4]:
        print(f"{name}   {shops[name]:7,} mails   costs {cost[name]:5,.0f} $   "
              f"{step(shops[name])}")
    print(f"the other 36 cost {sum(sorted(cost.values())[:36]) / 36:.0f} $ each")
