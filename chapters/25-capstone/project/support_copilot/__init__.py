"""Tallybook's support desk, put together from the projects of the earlier chapters."""

import sys
from pathlib import Path

CHAPTERS = Path(__file__).resolve().parents[3]
for chapter in ("05-prompt-engineering", "10-retrieval-augmented-generation",
                "21-llmops", "23-ai-safety"):
    sys.path.insert(0, str(CHAPTERS / chapter / "project"))
