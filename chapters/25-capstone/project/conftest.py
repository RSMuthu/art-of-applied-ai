import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import support_copilot  # noqa: E402, F401  (it knows where the older projects live)
