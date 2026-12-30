"""uv run python -m ai_gateway.load KEY: many people at once, and how long they wait."""

import asyncio
import os
import sys
import time

import httpx

URL = os.getenv("GATEWAY_URL", "http://127.0.0.1:8000") + "/v1/chat/completions"
THINGS = ["saddle", "chain", "bell", "pump", "lamp", "helmet", "lock", "basket"]


async def ask(client, number):
    thing = THINGS[number % len(THINGS)]
    body = {"model": "fast", "stream": True, "max_tokens": 40, "messages": [
        {"role": "user", "content": f"Question {number}. How do I choose a {thing}? "
         "One short sentence."}]}
    start, first, last = time.perf_counter(), None, ""
    async with client.stream("POST", URL, json=body) as reply:
        async for line in reply.aiter_lines():
            if line:
                first, last = first or time.perf_counter() - start, line
    return last == "data: [DONE]", first, time.perf_counter() - start


def show(name, seconds):
    seconds = sorted(seconds) or [0]
    middle, slow = (seconds[int(len(seconds) * share)] for share in (0.5, 0.95))
    return f"  {name}: the middle one {middle:.1f} s, 1 of 20 {slow:.1f} s"


async def main(key, people=(1, 4, 8), questions=20):
    async with httpx.AsyncClient(timeout=300, headers={"Authorization": f"Bearer {key}"}
                                 ) as client:
        for count in people:
            left, results = iter(range(count * 1000, count * 1000 + questions)), []

            async def person():
                for number in left:
                    results.append(await ask(client, number))

            start = time.perf_counter()
            await asyncio.gather(*(person() for _ in range(count)))
            good = [result for result in results if result[0]]
            print(f"{count} at the same time, {len(good)} of {questions} answered, "
                  f"{len(good) / (time.perf_counter() - start) * 60:.0f} a minute")
            print(show("first word", [first for _, first, _ in good]))
            print(show("last word ", [last for *_, last in good]), flush=True)


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1]))
