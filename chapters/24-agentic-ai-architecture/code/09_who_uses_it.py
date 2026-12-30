"""A platform team lists what it has built. Who uses it?"""

PARTS = {  # weeks of work, and the products that use it today
    "gateway for all models": (4, ["shop mails", "chat"]),
    "traces and costs": (5, ["shop mails", "chat"]),
    "eval runner": (6, ["shop mails"]),
    "prompt editor for everybody": (9, []),
    "agent framework": (14, []),
    "search as a service": (8, ["chat"]),
    "GPU cluster": (11, [])}


def verdict(users):
    if len(users) > 1:
        return "a platform"
    return f"belongs to {users[0]}" if users else "a guess"


if __name__ == "__main__":
    for part, (work, users) in PARTS.items():
        print(f"{part:30} {work:3} weeks   used by {len(users)}   {verdict(users)}")
    shared = sum(work for work, users in PARTS.values() if len(users) > 1)
    nobody = sum(work for work, users in PARTS.values() if not users)
    print(f"\n{sum(work for work, _ in PARTS.values())} weeks of work: {shared} for "
          f"something shared, {nobody} for something that nobody uses")
