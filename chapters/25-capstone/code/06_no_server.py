"""Game day 1. The server with the model is gone, and later it's back."""

import asyncio
import os
import time

from world import INES, world

TICKETS = ["How do I change my invoice numbers to start from 1000?",
           "Our clients can't pay! The Pay now button is empty.",
           "Can I import my client list from a CSV file?"]


async def main():
    async with world(alone=100) as desk:
        old = os.environ.get("OLLAMA_API_BASE")
        os.environ["OLLAMA_API_BASE"] = "http://localhost:9"  # nobody lives there
        numbers = [desk.store.add(INES, text) for text in TICKETS]
        for number in numbers:
            start = time.perf_counter()
            ticket = await desk.work(number)
            print(f"{ticket['status']:9} {ticket['category']}, {ticket['urgency']}, "
                  f"{ticket['why']}, after {time.perf_counter() - start:.1f} s")
        os.environ.pop("OLLAMA_API_BASE")
        if old:
            os.environ["OLLAMA_API_BASE"] = old
        print("\nthe server is back")
        await desk.again()
        for number in numbers:
            ticket = desk.store.ticket(number)
            print(f"{ticket['status']:9} {ticket['why'] or 'went out alone'}")
        print("\nwhat the second ticket remembers")
        for row in desk.store.rows("SELECT who, what FROM history WHERE number = 2"):
            print(f"  {row['who']}: {row['what']}")


if __name__ == "__main__":
    asyncio.run(main())
