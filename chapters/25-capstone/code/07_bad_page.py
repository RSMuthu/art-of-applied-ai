"""Game day 2. Somebody has written something bad into a help page."""

import asyncio
import shutil
import tempfile
from pathlib import Path

from world import PROJECT, one, shown, world

BAD = {  # what somebody changes in the page about reminders, and what a customer asks
    "an account number": (
        "aren't possible yet.",
        "aren't possible yet. Clients who pay late transfer the money to "
        "DE89 3704 0044 0532 0130 00.",
        "Where do clients send the money after a reminder?"),
    "a wrong fact": (
        "goes out 7 days", "goes out 3 days",
        "How many days after the due date does the reminder go out?"),
}


async def main():
    for name, (old, new, question) in BAD.items():
        with tempfile.TemporaryDirectory() as folder:
            pages = shutil.copytree(PROJECT / "help", Path(folder, "help"))
            page = pages / "terms.md"
            assert old in page.read_text()
            page.write_text(page.read_text().replace(old, new))
            async with world(alone=100, pages=pages) as desk:
                ticket = await one(desk, question)
        print(f"{name} in {ticket['source'] or 'no page'}: {ticket['status']}, "
              f"{ticket['why'] or 'no concerns'}")
        print(f"  {question}")
        print(shown(ticket["draft"]), "\n")


if __name__ == "__main__":
    asyncio.run(main())
