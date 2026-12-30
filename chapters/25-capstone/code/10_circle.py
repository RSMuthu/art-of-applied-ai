"""Game day 5. One ticket always breaks, and there's a job that tries again."""

import asyncio

from world import INES, calls, desk, steps, world

BAD = "How do I add a logo? (this one breaks it)"
write = steps.write


def breaks(ticket, facts):
    if ticket == BAD:  # we ask for real, and play a reply that nobody can use
        write(ticket, facts)
        raise ValueError("no usable reply")
    return write(ticket, facts)


async def main():
    steps.write = breaks
    for name, tries in (("without a limit", 10**6), ("at most three times", 3)):
        desk.TRIES = tries
        async with world(alone=100) as open_desk:
            calls.clear()
            await open_desk.work(open_desk.store.add(INES, BAD))
            once = len(calls)
            for _ in range(10):  # ten minutes
                await open_desk.again()
        print(f"{name}: {len(calls)} calls in ten minutes, {once} of them for the "
              f"first try, {sum(a + b for a, b in calls):,} tokens")


if __name__ == "__main__":
    asyncio.run(main())
