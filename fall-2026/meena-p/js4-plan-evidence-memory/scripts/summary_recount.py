"""Recompute every number in a summary file from the files it names (src/checks.summary_recount).

Usage: .venv/bin/python scripts/summary_recount.py runs/<summary>.md
Exit 0 on PASS, 1 on FAIL (each mismatch listed as claim value vs recomputed value).
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.checks import summary_recount  # noqa: E402

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(2)
    passed, lines = summary_recount(Path(sys.argv[1]), ROOT)
    print("\n".join(lines))
    sys.exit(0 if passed else 1)
