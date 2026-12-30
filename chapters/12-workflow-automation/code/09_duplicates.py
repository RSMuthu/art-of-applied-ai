"""Step 812 of 1,000 fails, and somebody starts the job again. Who gets paid twice?"""

import sqlite3

INVOICES = [(f"INV-{n}", 100.0) for n in range(1, 1001)]


def ledger():
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE plain (invoice TEXT, amount REAL)")
    db.execute("CREATE TABLE once (invoice TEXT PRIMARY KEY, amount REAL)")
    return db


def post(db, table, invoice, amount):
    """`once` has a key, so the same invoice can't get in a second time."""
    if table == "plain":
        db.execute("INSERT INTO plain VALUES (?, ?)", (invoice, amount))
    else:
        db.execute("INSERT INTO once VALUES (?, ?) ON CONFLICT DO NOTHING",
                   (invoice, amount))


def job(db, table, broken_at=None):
    for n, (invoice, amount) in enumerate(INVOICES, 1):
        if n == broken_at:
            raise ConnectionError(f"the bank didn't answer at invoice {n}")
        post(db, table, invoice, amount)


if __name__ == "__main__":
    db = ledger()
    for table, name in (("plain", "without a key"), ("once", "with a key")):
        try:
            job(db, table, broken_at=812)
        except ConnectionError as error:
            print(f"{name}: {error}, so we start again")
        job(db, table)
        rows, invoices = db.execute(
            f"SELECT count(*), count(DISTINCT invoice) FROM {table}").fetchone()
        print(f"  {rows:,} payments for {invoices:,} invoices, "
              f"{(rows - invoices) * 100:,} euros too much\n")
