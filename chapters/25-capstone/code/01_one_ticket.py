"""Two tickets go all the way through, and every step says what it has done."""

import asyncio

from world import calls, one, shown, world

TICKETS = [
    "Is there a way to set default payment terms to Net 30 for all new clients?",
    "We were charged twice in December. Please send one of them back today.",
]


async def main():
    async with world() as desk:
        for text in TICKETS:
            calls.clear()
            ticket = await one(desk, text)
            state = await desk.graph.aget_state(desk.thread(ticket["number"]))
            print(f"{ticket['number']}. {text}")
            print(f"  label    {ticket['category']}, {ticket['urgency']}")
            for place in state.values["facts"]:
                print(f"  look up  {place}")
            print(f"  write    from {ticket['source'] or 'no page'}")
            print(shown(ticket["draft"]))
            print(f"  person?  {ticket['why']}")
            print(f"  {len(calls)} calls, {sum(a for a, _ in calls)} tokens in, "
                  f"{sum(b for _, b in calls)} out\n")


if __name__ == "__main__":
    asyncio.run(main())
