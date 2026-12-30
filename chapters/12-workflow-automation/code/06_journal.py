"""A workflow that survives a crash, in a few lines: write down every finished step."""

import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import time

STEPS = ["read the mail", "check the sums", "ask for approval", "post to the ledger"]


def once(db, run, step, work):
    """Do the work and write down the result. After a restart, only read it."""
    row = db.execute("SELECT result FROM journal WHERE run = ? AND step = ?",
                     (run, step)).fetchone()
    if row:
        print(f"  {step:20} already done", flush=True)
        return json.loads(row[0])
    result = work()
    with db:  # commits, so the line is on the disk before the next step starts
        db.execute("INSERT INTO journal VALUES (?, ?, ?)",
                   (run, step, json.dumps(result)))
    print(f"  {step:20} done", flush=True)
    return result


def workflow(path, crash_before=None):
    db = sqlite3.connect(path)
    db.execute("CREATE TABLE IF NOT EXISTS journal "
               "(run TEXT, step TEXT, result TEXT, PRIMARY KEY (run, step))")
    for step in STEPS:
        if step == crash_before:
            print("  -- somebody pulls the plug --", flush=True)
            os._exit(1)  # no goodbye, like a real crash
        once(db, "RT-2041", step, lambda: time.sleep(0.1))


if __name__ == "__main__":
    if len(sys.argv) > 1:
        workflow(*sys.argv[1:])
    else:
        with tempfile.TemporaryDirectory() as folder:
            command = [sys.executable, __file__, os.path.join(folder, "journal.db")]
            print("first run", flush=True)
            subprocess.run([*command, "ask for approval"])
            print("second run", flush=True)
            subprocess.run(command)
