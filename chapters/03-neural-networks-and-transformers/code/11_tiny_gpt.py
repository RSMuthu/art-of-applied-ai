"""The project: train a GPT with a million weights on Shakespeare's plays."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "project"))
from tiny_gpt.train import main  # noqa: E402

main()
