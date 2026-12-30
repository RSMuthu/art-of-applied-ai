import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
collect_ignore = ["example"]  # its tests fail on purpose, until the loop has run
