"""The whole way with one command, and once more with another date."""

import shutil
import sys
import time
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1] / "project"
sys.path.insert(0, str(PROJECT))
from ticket_tuner.__main__ import main  # noqa: E402

if __name__ == "__main__":
    start = time.time()
    main(PROJECT / "triage")  # this is what `python -m ticket_tuner triage` does
    print(f"\n{(time.time() - start) / 60:.0f} minutes\n\nthe same with another date:")
    # The same exercises again. The rest is made anew, because all of it sees the date
    other = PROJECT / "triage" / "work" / "another-day"
    shutil.rmtree(other, ignore_errors=True)
    (other / "work").mkdir(parents=True)
    for file in ("exam.jsonl", "work/raw.jsonl"):
        shutil.copy(PROJECT / "triage" / file, other / file)
    plan = (PROJECT / "triage" / "job.toml").read_text()
    (other / "job.toml").write_text(plan.replace("24 Dec 2026", "31 Dec 2026"))
    main(other)
