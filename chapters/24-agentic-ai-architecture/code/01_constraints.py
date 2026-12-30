"""First the walls, then the furniture. What's left when all rules are applied?"""

OPTIONS = {  # our estimates for Tolk; the money comes from 03_bill and 05_rent_or_call
    "large model, API in the US": {"region": "US", "dollars": 10_400, "weeks": 2,
                                   "night duty": False},
    "large model, API in the EU": {"region": "EU", "dollars": 11_400, "weeks": 3,
                                   "night duty": False},
    "middle model, API in the EU": {"region": "EU", "dollars": 5_700, "weeks": 3,
                                    "night duty": False},
    "small model, API in the EU": {"region": "EU", "dollars": 640, "weeks": 3,
                                   "night duty": False},
    "open model, rented GPUs": {"region": "EU", "dollars": 9_400, "weeks": 10,
                                "night duty": True},
    "open model, own servers": {"region": "EU", "dollars": 7_000, "weeks": 40,
                                "night duty": True}}
WALLS = {  # what we may not do, and who said it
    "customer data stays in the EU (contract)": lambda o: o["region"] == "EU",
    "under 10,000 dollars a month (finance)": lambda o: o["dollars"] < 10_000,
    "live before the summer sale, 16 weeks (sales)": lambda o: o["weeks"] <= 16,
    "nobody can do night duty (operations)": lambda o: not o["night duty"]}


def left(options, walls):
    return {name for name, o in options.items() if all(wall(o) for wall in walls)}


if __name__ == "__main__":
    print(f"{len(OPTIONS)} options")
    for n, name in enumerate(WALLS, 1):
        rest = left(OPTIONS, list(WALLS.values())[:n])
        print(f"{len(rest)} left after: {name}")
    print("\nwhat would we win if somebody moved the wall?")
    rest = left(OPTIONS, WALLS.values())
    for name in WALLS:
        others = [wall for other, wall in WALLS.items() if other != name]
        won = left(OPTIONS, others) - rest
        print(f"  {name}: {', '.join(sorted(won)) or 'nothing'}")
    print("\nstill in the race:", ", ".join(sorted(rest)))
