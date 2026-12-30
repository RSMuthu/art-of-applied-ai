"""Recall and MRR for three ways to cut documents, with 24 questions."""

import runpy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "project"))

if __name__ == "__main__":
    runpy.run_module("doc_search.eval", run_name="__main__")
