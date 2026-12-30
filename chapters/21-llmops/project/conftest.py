import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import triage_ops  # noqa: E402, F401  (it knows where chapter 5's `triage` lives)
