"""One long document, and everybody else has to wait. Unless we cut it into pieces."""

import random

READ = 5000  # tokens that the GPU reads in a second
WRITE = 0.02  # seconds for one step, in which each seat writes one token
ANSWER = 100  # tokens


def requests(count=1000, seed=20):
    """When somebody asks, and how long the prompt is. One of 50 sends a document."""
    dice, now, found = random.Random(seed), 0.0, []
    for _ in range(count):
        now += dice.expovariate(2)
        found.append((now, 20_000 if dice.random() < 0.02 else dice.randint(200, 800)))
    return found


def run(line, piece):
    """For each prompt, the seconds to the first token and the longest break."""
    line = [{"asked": asked, "prompt": prompt, "unread": prompt, "left": ANSWER,
             "break": 0.0} for asked, prompt in line]
    now, seats, done = 0.0, [], []
    while line or seats:
        while line and line[0]["asked"] <= now:
            seats.append(line.pop(0))
        if not seats:
            now = line[0]["asked"]
            continue
        room = piece  # tokens that may be read in this step
        for seat in sorted(seats, key=lambda seat: seat["unread"]):
            part = min(seat["unread"], room)
            seat["unread"], room = seat["unread"] - part, room - part
            now += part / READ
        now += WRITE
        for seat in [seat for seat in seats if not seat["unread"]]:
            seat.setdefault("first", now - seat["asked"])
            seat["break"] = max(seat["break"], now - seat.get("last", now))
            seat["last"], seat["left"] = now, seat["left"] - 1
            if not seat["left"]:
                seats.remove(seat)
                done.append(seat)
    return done


if __name__ == "__main__":
    print("                         short prompts:                     documents:")
    print("                         first word        longest break    first word")
    print("                         middle  1 of 100  middle  1 of 100  middle")
    for name, piece in (("whole prompts", 10**9), ("pieces of 512 tokens", 512)):
        done = run(requests(), piece)
        short = [seat for seat in done if seat["prompt"] < 1000]
        shown = [sorted(seat[what] for seat in short)[int(len(short) * share)]
                 for what in ("first", "break") for share in (0.5, 0.99)]
        long = sorted(seat["first"] for seat in done if seat["prompt"] >= 1000)
        shown.append(long[len(long) // 2])
        print(f"{name:22}" + "".join(f"{seconds:7.2f} s" for seconds in shown))
