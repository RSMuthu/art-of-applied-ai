"""Chapter 5's ticket-triage, in operation: traces, releases, a gate and a switch."""

import sys
from pathlib import Path

CHAPTER_5 = Path(__file__).resolve().parents[3] / "05-prompt-engineering"
sys.path.insert(0, str(CHAPTER_5 / "project"))
