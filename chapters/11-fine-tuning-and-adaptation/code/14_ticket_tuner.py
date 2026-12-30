"""The whole way with one command. This is what `python -m ticket_tuner triage` does."""

import sys
import time
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1] / "project"
sys.path.insert(0, str(PROJECT))
from ticket_tuner.__main__ import main  # noqa: E402

if __name__ == "__main__":
    start = time.time()
    main(PROJECT / "triage")
    print(f"\n{(time.time() - start) / 60:.0f} minutes")
