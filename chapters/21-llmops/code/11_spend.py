"""Who spent the money, and how early could we have known?"""

import random
from collections import Counter

IN, OUT = 3 / 1e6, 15 / 1e6  # dollars for a token. Put in your own prices
TENANTS = {"harbour-bakery": 9, "bike-barn": 14, "north-legal": 22, "lumen-studio": 6}
FEATURES = {"label": (550, 14), "reply": (900, 160), "agent": (6_000, 700)}
BUDGET = 60  # dollars a month for each tenant
LOOP = "lumen-studio"  # its agent asks itself again and again, for 28 hours
FROM, TO = (9, 14), (10, 18)  # day and hour, until somebody noticed


def month(dice, days=30, cap=None):
    """Every call: day, hour, tenant, feature, dollars. The cap is for one day."""
    today = Counter()

    def paid(day, hour, tenant, feature):
        price = cost(feature)
        if cap and today[tenant, day] + price > cap:
            return  # a friendly "that's all for today", and a message to a person
        today[tenant, day] += price
        yield day, hour, tenant, feature, price

    for day in range(1, days + 1):
        for hour in range(24):
            for tenant, busy in TENANTS.items():
                for _ in range(busy if 8 <= hour < 18 else 0):
                    feature = dice.choices(list(FEATURES), (6, 3, 1))[0]
                    yield from paid(day, hour, tenant, feature)
                if tenant == LOOP and FROM <= (day, hour) < TO:
                    for _ in range(120):
                        yield from paid(day, hour, tenant, "agent")


def cost(feature):
    tokens_in, tokens_out = FEATURES[feature]
    return tokens_in * IN + tokens_out * OUT


def table(calls, column):
    total = Counter()
    for call in calls:
        total[call[column]] += call[4]
    return total


def alarms(calls):
    """When does each rule ring for the first time? Hours count from the first day."""
    spent, by_tenant, by_hour, first = 0, Counter(), Counter(), {}
    even = BUDGET / (30 * 24)  # what a tenant may spend in an hour, evenly spread
    for day, hour, tenant, _, dollars in calls:
        spent += dollars
        by_tenant[tenant] += dollars
        by_hour[tenant, day, hour] += dollars
        for name, rings in (
                ("all of us: half of the money", spent > 0.5 * BUDGET * len(TENANTS)),
                ("one tenant: 80% of its money", by_tenant[tenant] > 0.8 * BUDGET),
                ("one tenant: 14 times too fast",
                 by_hour[tenant, day, hour] > 14.4 * even)):
            if rings and name not in first:
                first[name] = (day, hour, tenant, by_tenant[LOOP])
    return first


if __name__ == "__main__":
    calls = list(month(random.Random(21)))
    total = sum(c[4] for c in calls)
    for column, name in ((2, "tenant"), (3, "feature")):
        print(f"{name:16} dollars   share")
        for key, dollars in table(calls, column).most_common():
            print(f"{key:16} {dollars:7.2f} {dollars / total:7.0%}")
        print()
    print(f"the budget is {BUDGET} dollars for each, and {LOOP}'s agent loops")
    print(f"from day {FROM[0]}, {FROM[1]}:00 until day {TO[0]}, {TO[1]}:00\n")
    print(f"{'the alarm':32} rings in the hour from   it has spent")
    for name, (day, hour, tenant, dollars) in alarms(calls).items():
        print(f"{name:32} day {day:2}, {hour:02}:00 {dollars:22.2f}")
    capped = table(month(random.Random(21), cap=BUDGET / 10), 2)
    print(f"\nwith a cap of {BUDGET / 10:.0f} dollars a day, {LOOP} spends "
          f"{capped[LOOP]:.2f} in the month")
