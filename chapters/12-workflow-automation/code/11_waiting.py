"""An approval waits for three weeks. Give each request a deadline and a deputy."""

from dataclasses import dataclass, field
from datetime import datetime, timedelta

CHAIN = ["Marek", "Camille", "Jonas"]  # who is asked, one after another
WAIT = timedelta(days=2)


@dataclass
class Request:
    invoice: str
    asked_at: datetime
    level: int = 0
    log: list = field(default_factory=list)


def tick(request, now):
    """Runs every hour. Moves a request on, or gives up in the safe direction."""
    if request.level >= len(CHAIN) or now - request.asked_at < WAIT:
        return
    request.level += 1
    request.asked_at = now
    late = f"{now:%a %d %b %H:%M}  no answer from {CHAIN[request.level - 1]}, "
    request.log.append(late + (f"asking {CHAIN[request.level]}"
                               if request.level < len(CHAIN) else
                               "so nothing is paid"))


if __name__ == "__main__":
    now = datetime(2026, 7, 6, 9)
    request = Request("MZ-311", now)
    print(f"{now:%a %d %b %H:%M}  59,040.00 euros for MZ-311, asking {CHAIN[0]}")
    for _ in range(21 * 24):
        now += timedelta(hours=1)
        tick(request, now)
    print("\n".join(request.log))
