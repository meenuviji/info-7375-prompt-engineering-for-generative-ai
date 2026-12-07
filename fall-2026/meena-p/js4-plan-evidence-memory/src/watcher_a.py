"""Watcher A: the JS3 filter that implements FILTER.md at f526811d (PLAN amendment A1).

Runs src/filter_v3.py (copied from JS3 ef587a5). Before filtering it checks that
src/FILTER.md (a byte-identical copy of JS3's FILTER.md, amendment A3) has SHA-256
f526811d...; on a mismatch it refuses (O20: SHA_MISMATCH). Step 3 reads only src/FILTER.md.
"""

import hashlib
from pathlib import Path

from . import filter_v3

ROOT = Path(__file__).resolve().parent.parent
FILTER_MD = ROOT / "src" / "FILTER.md"   # amendment A3
FILTER_MD_SHA256 = "f526811d11e02a86d286c9808bb75b8bf3f38cadbd78dd331ca51c182cfb6000"
FILTER_VERSION = "FILTER.md f526811d; Version line says v1, rules are X1-X5 (v3)"   # A1, verbatim
COLUMNS = ["id", "decision", "score", "rules_fired", "filter_version", "filter_md_sha256"]


class FilterShaMismatch(Exception):
    """PLAN §4: SHA_MISMATCH on FILTER.md."""


def require_filter_md(path: Path = FILTER_MD) -> str:
    found = hashlib.sha256(Path(path).read_bytes()).hexdigest() if Path(path).exists() else "(file missing)"
    if found != FILTER_MD_SHA256:
        raise FilterShaMismatch(f"SHA_MISMATCH: FILTER.md expected {FILTER_MD_SHA256}, found {found}")
    return found


def evaluate(posting) -> dict:
    r = filter_v3.evaluate(posting.title, posting.location, posting.description)
    return {"id": posting.id, "decision": r.decision, "score": r.score, "rules_fired": ";".join(r.rules_fired),
            "filter_version": FILTER_VERSION, "filter_md_sha256": FILTER_MD_SHA256}
