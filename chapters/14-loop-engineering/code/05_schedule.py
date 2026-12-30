"""Two workers, three jobs on a timer, and a worker that dies in the middle of one."""

import sqlite3
from datetime import datetime, timedelta

LEASE = timedelta(minutes=10)


def claim(db, worker, now):
    """One statement, so two workers can never take the same job."""
    row = db.execute(
        "UPDATE jobs SET worker = ?, until = ? WHERE name = ("
        "  SELECT name FROM jobs WHERE due <= ? AND NOT done"
        "  AND (until IS NULL OR until <= ?) ORDER BY due LIMIT 1) RETURNING name",
        (worker, str(now + LEASE), str(now), str(now))).fetchone()
    return row and row[0]


def finish(db, worker, name):
    """Only if it's still ours. After the lease somebody else may have it."""
    return db.execute("UPDATE jobs SET done = 1 WHERE name = ? AND worker = ?",
                      (name, worker)).rowcount == 1


if __name__ == "__main__":
    db = sqlite3.connect(":memory:", isolation_level=None)
    db.execute("CREATE TABLE jobs (name PRIMARY KEY, due, worker, until, done "
               "DEFAULT 0)")
    start = datetime(2026, 7, 6, 6, 0)
    db.executemany("INSERT INTO jobs (name, due) VALUES (?, ?)", [
        ("sort the new mails", str(start)),
        ("check the open invoices", str(start + timedelta(minutes=1))),
        ("write the morning report", str(start + timedelta(minutes=5)))])
    needs = {"sort the new mails": 3, "check the open invoices": 4,
             "write the morning report": 2}  # minutes
    busy = {"A": None, "B": None}
    for minute in range(25):
        now = start + timedelta(minutes=minute)
        for worker in list(busy):
            if busy[worker] and busy[worker][1] <= now:
                name = busy[worker][0]
                print(f"{now:%H:%M}  {worker} is done: {name}")
                finish(db, worker, name)
                busy[worker] = None
            if not busy[worker] and (name := claim(db, worker, now)):
                print(f"{now:%H:%M}  {worker} takes: {name}")
                busy[worker] = (name, now + timedelta(minutes=needs[name]))
        if minute == 2:
            print(f"{now:%H:%M}  B dies")
            del busy["B"]
