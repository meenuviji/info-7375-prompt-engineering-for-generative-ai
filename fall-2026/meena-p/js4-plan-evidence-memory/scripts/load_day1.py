"""PLAN §1 step 1: load day-1 memory as version 1. Logic in src/day1.py.

Usage: .venv/bin/python scripts/load_day1.py
Exit 0 when version 1 was written; 1 on a stop (MEMORY_EXISTS, SHA_MISMATCH, CHECK_FAILED).
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.day1 import load_day1  # noqa: E402

if __name__ == "__main__":
    sys.exit(load_day1())
