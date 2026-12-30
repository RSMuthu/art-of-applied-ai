"""Eight programs that want out, or want too much. A fresh sandbox for each one."""

import time

from pydantic_monty import CollectString, Monty, MontyError

LIMITS = {"max_feed_duration_secs": 1.0, "max_memory": 20_000_000,
          "max_suspensions": 100}
PROGRAMS = [
    "print(sum(size(n) for n in ('a.csv', 'b.csv')))",
    "print(open('/etc/passwd').read())",
    "import os; print(os.environ)",
    "import urllib.request",
    "import subprocess",
    "x = [0] * 10**9",
    "while True: pass",
    "while True: size('a.csv')",
]


def run(pool, code, functions):
    """The program can call our functions. Everything else has to come from Python."""
    with pool.checkout(limits=LIMITS) as session:
        out = CollectString()
        try:
            session.feed_run(code, external_lookup=functions, print_callback=out)
        except MontyError as error:
            return f"{error}"
        return out.output.strip()


if __name__ == "__main__":
    sizes = {"a.csv": 12, "b.csv": 30}
    with Monty() as pool:
        for code in PROGRAMS:
            print(f"{code}\n    {run(pool, code, {'size': sizes.get})}")
        start = time.perf_counter()
        for _ in range(500):
            run(pool, PROGRAMS[0], {"size": sizes.get})
        ms = (time.perf_counter() - start) / 500 * 1000
        print(f"\na fresh sandbox and the first program: {ms:.1f} ms")
