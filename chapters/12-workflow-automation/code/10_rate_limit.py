"""A hundred calls at once, and the provider allows eight. What happens to the rest?"""

import asyncio
import random

AT_ONCE = 8        # what the provider allows
random.seed(1)


class TooMany(Exception):
    """The provider's answer 429."""


class Provider:
    """Stands in for an API. It refuses a call if eight are already running."""
    busy = refused = 0

    async def call(self):
        if self.busy >= AT_ONCE:
            self.refused += 1
            raise TooMany
        self.busy += 1
        await asyncio.sleep(0.02)
        self.busy -= 1


async def with_retry(call, tries=6):
    """Wait longer after each refusal, and never exactly as long as the others."""
    for n in range(tries):
        try:
            return await call()
        except TooMany:
            if n == tries - 1:
                raise
            await asyncio.sleep(0.02 * 2 ** n * random.uniform(0.5, 1.5))


async def all_at_once(api):
    return [api.call() for _ in range(100)]


async def retry_only(api):
    return [with_retry(api.call) for _ in range(100)]


async def eight_and_retry(api):
    door = asyncio.Semaphore(AT_ONCE)

    async def one():
        async with door:
            return await with_retry(api.call)
    return [one() for _ in range(100)]


async def main():
    print("way                    done   lost   refusals     time")
    loop = asyncio.get_running_loop()
    for way in (all_at_once, retry_only, eight_and_retry):
        api, start = Provider(), loop.time()
        results = await asyncio.gather(*await way(api), return_exceptions=True)
        lost = sum(isinstance(r, TooMany) for r in results)
        print(f"{way.__name__.replace('_', ' '):22} {100 - lost:4} {lost:6} "
              f"{api.refused:10} {loop.time() - start:6.2f} s")


if __name__ == "__main__":
    asyncio.run(main())
