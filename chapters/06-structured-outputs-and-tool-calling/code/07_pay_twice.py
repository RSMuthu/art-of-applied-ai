"""A payment, a lost reply and a retry, without and with an idempotency key."""

import sqlite3

db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE payments (key TEXT UNIQUE, payee TEXT, cents INTEGER)")


def pay(payee, cents, key=None):
    """A second insert with the same key does nothing. NULL keys never clash."""
    with db:
        db.execute("INSERT INTO payments VALUES (?, ?, ?) ON CONFLICT DO NOTHING",
                   (key, payee, cents))


def flaky_pay(attempt, **payment):
    pay(**payment)  # the money has moved
    if attempt == 1:
        raise TimeoutError("no reply after 10 s")  # and the caller doesn't know


def with_retry(**payment):
    for attempt in (1, 2, 3):
        try:
            return flaky_pay(attempt, **payment)
        except TimeoutError as e:
            print(f"  attempt {attempt}: {e}, trying again")


def paid(payee):
    return db.execute("SELECT count(*), sum(cents) / 100.0 FROM payments "
                      "WHERE payee = ?", (payee,)).fetchone()


if __name__ == "__main__":
    print("no key")
    with_retry(payee="Figma", cents=4500)
    print("  payments and total:", paid("Figma"))
    print("key made from the expense")
    with_retry(payee="GitHub", cents=4500, key="expense-1042")
    print("  payments and total:", paid("GitHub"))
