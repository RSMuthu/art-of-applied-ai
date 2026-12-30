"""The project's comparison: 1,000 bank messages, a classifier, an LLM, and both."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "project"))
from ticket_priority.compare import main  # noqa: E402

main()
