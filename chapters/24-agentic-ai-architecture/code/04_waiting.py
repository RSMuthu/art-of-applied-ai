"""A server with eight seats. When does the line in front of it get long?"""

import heapq
import random

SEATS, SECONDS = 8, 6.0  # answers at the same time, and the average time for one


def waits(load, mails=40_000, seed=24):
    """Seconds in the line, for each mail. The load is the share of busy seats."""
    dice = random.Random(seed)
    free_at, now, line = [0.0] * SEATS, 0.0, []
    for _ in range(mails):
        now += dice.expovariate(load * SEATS / SECONDS)  # mails don't make appointments
        start = max(now, heapq.heappop(free_at))
        heapq.heappush(free_at, start + dice.expovariate(1 / SECONDS))
        line.append(start - now)
    return sorted(line)


if __name__ == "__main__":
    print("busy   mails a minute   middle wait   1 of 20 waits   1 of 100 waits")
    for load in (0.5, 0.7, 0.8, 0.9, 0.95, 0.99):
        line = waits(load)
        at = [line[int(len(line) * share)] for share in (0.5, 0.95, 0.99)]
        print(f"{load:4.0%} {load * SEATS / SECONDS * 60:12.0f} {at[0]:13.1f} s "
              f"{at[1]:13.1f} s {at[2]:14.1f} s")
