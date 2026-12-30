"""Two loops share twenty jobs and one progress file. How often is each job done?"""

import json
import os
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

JOBS = 20


def shared_file(folder, loop, worked):
    """Read what's done, take the next one, write the file. The other does it, too."""
    file = folder / "progress.json"
    while True:
        done = json.loads(file.read_text() or "[]")
        still_open = [job for job in range(JOBS) if job not in done]
        if not still_open:
            return
        time.sleep(0.003)  # the work, and the bill for it
        worked.append((loop, still_open[0]))
        new = folder / f"{loop}.tmp"
        new.write_text(json.dumps([*done, still_open[0]]))
        new.replace(file)  # at least nobody ever reads half a file


def one_claim_each(folder, loop, worked):
    """A file for each job. The system lets only one loop create it."""
    for job in range(JOBS):
        try:
            os.close(os.open(folder / f"job-{job}", os.O_CREAT | os.O_EXCL))
        except FileExistsError:
            continue  # the other loop has it
        time.sleep(0.003)
        worked.append((loop, job))


def run(way):
    worked = []
    with tempfile.TemporaryDirectory() as name:
        folder = Path(name)
        (folder / "progress.json").write_text("[]")
        with ThreadPoolExecutor(2) as pool:
            for future in [pool.submit(way, folder, loop, worked) for loop in "AB"]:
                future.result()
    return worked


if __name__ == "__main__":
    print(f"{JOBS} jobs for two loops")
    for way in (shared_file, one_claim_each):
        worked = run(way)
        by_a = sum(loop == "A" for loop, _ in worked)
        print(f"{way.__name__.replace('_', ' '):15} {len(worked)} times worked, "
              f"{by_a} by A and {len(worked) - by_a} by B")
