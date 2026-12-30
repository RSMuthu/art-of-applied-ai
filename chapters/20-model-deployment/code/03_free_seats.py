"""A bus or a chairlift? Two ways to fill the seats of a GPU."""

import random

SEATS, STEP = 8, 0.02  # seconds for one step, and each step writes one token per seat


def requests(count=200, seed=20):
    """When somebody asks, and how many tokens the answer will have."""
    dice, now, found = random.Random(seed), 0.0, []
    for _ in range(count):
        now += dice.expovariate(1.6)
        found.append((now, dice.choice([20, 40, 60, 100, 200, 400])))
    return found


def run(line, wait_for_all):
    """Seconds that each one waited for a seat, and how full the seats were."""
    line, seats, now, waits, used, steps = list(line), [], 0.0, [], 0, 0
    while line or seats:
        if not (wait_for_all and seats):  # the bus only takes people at the terminus
            while line and len(seats) < SEATS and line[0][0] <= now:
                asked, tokens = line.pop(0)
                waits.append(now - asked)
                seats.append(tokens)
        if not seats:
            now = line[0][0]
            continue
        seats = [left - 1 for left in seats if left > 1]  # each writes one token
        used, steps, now = used + len(seats), steps + 1, now + STEP
    return sorted(waits), used / steps / SEATS


if __name__ == "__main__":
    print("                          seats in use   wait, middle   wait, 1 of 20")
    for name, bus in (("all in, all out", True), ("a free seat is filled", False)):
        waits, share = run(requests(), bus)
        print(f"{name:26}{share:11.0%}{waits[len(waits) // 2]:13.1f} s"
              f"{waits[int(len(waits) * 0.95)]:14.1f} s")
