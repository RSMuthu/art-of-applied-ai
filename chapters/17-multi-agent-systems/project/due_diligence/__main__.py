"""python -m due_diligence documents "Should we buy Paju Trailers?" > report.md"""

import argparse
import sys

from .crew import Crew, OverBudget

parser = argparse.ArgumentParser(prog="due_diligence")
parser.add_argument("documents", help="a folder with .md files")
parser.add_argument("question")
parser.add_argument("--workers", type=int, default=3, choices=range(1, 9))
parser.add_argument("--budget", type=int, default=80_000, help="tokens for all agents")
given = parser.parse_args()

try:
    print(Crew(given.documents, workers=given.workers,
               budget=given.budget).run(given.question))
except (OverBudget, ValueError) as error:
    sys.exit(f"Stopped: {error}")
