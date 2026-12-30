"""All 20 tickets, with the copilot as it is today."""

import asyncio

import world  # noqa: F401  first, because it knows where the project is

from support_copilot import exam

if __name__ == "__main__":
    asyncio.run(exam.main(None))
