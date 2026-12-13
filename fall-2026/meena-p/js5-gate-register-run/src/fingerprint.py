"""The batch fingerprint (APPROVAL.md section 3).

sha256 of canonical JSON of {"scope": ..., "batch_index": i, "batch_count": n, "postings": [...]},
where the postings are sorted by id and each carries exactly the bound fields of APPROVAL.md
section 1. batch_index and batch_count are hashed too (added 2026-12-13, weakness 8 of the prompts/02_gate.md report), so a batch
file whose index is edited (e.g. batch 4 relabelled as batch 1 to get past the 3-batch limit)
no longer matches the approval of the original batch. Canonical JSON:
json.dumps(sort_keys=True, separators=(",", ":"), ensure_ascii=False), encoded as UTF-8.

Only bound fields go in. Evidence carried beside a posting (URL check, watcher results) is
not bound, so a later URL check can change the evidence without changing the fingerprint;
the gate reads that evidence directly (src/gate.py).
"""

import hashlib
import json

# APPROVAL.md section 1, "Bound fields per posting", in that order.
BOUND_FIELDS = ("id", "title", "location", "absolute_url", "pay_span_text", "sponsorship_result",
                "listing_sha256")
SCOPE_FIELDS = ("board", "run_id", "fetch_date", "listing_fetched_at")


class FingerprintError(ValueError):
    """A batch is missing a bound or scope field, so no fingerprint can be computed."""


def id_sort_key(posting_id: str):
    """Sort order for "sorted by id": numeric ids by value, then any non-numeric
    (constructed) ids by string. All real Greenhouse ids are numeric."""
    s = str(posting_id)
    return (0, int(s), s) if s.isdigit() else (1, 0, s)


def bound(posting: dict) -> dict:
    missing = [f for f in BOUND_FIELDS if f not in posting]
    if missing:
        raise FingerprintError(f"posting {posting.get('id')!r} is missing bound fields {missing}")
    return {f: posting[f] for f in BOUND_FIELDS}


def canonical_bytes(scope: dict, postings, batch_index, batch_count) -> bytes:
    missing = [f for f in SCOPE_FIELDS if f not in (scope or {})]
    if missing:
        raise FingerprintError(f"scope is missing {missing}")
    for name, value in (("batch_index", batch_index), ("batch_count", batch_count)):
        if not isinstance(value, int) or isinstance(value, bool):
            raise FingerprintError(f"{name} must be an integer, found {value!r}")
    doc = {"scope": {f: scope[f] for f in SCOPE_FIELDS}, "batch_index": batch_index, "batch_count": batch_count,
           "postings": sorted((bound(p) for p in postings), key=lambda p: id_sort_key(p["id"]))}
    return json.dumps(doc, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def fingerprint(scope: dict, postings, batch_index, batch_count) -> str:
    return hashlib.sha256(canonical_bytes(scope, postings, batch_index, batch_count)).hexdigest()


def batch_fingerprint(batch: dict) -> str:
    """Recomputed from the batch's scope, batch_index, batch_count and postings; never read
    from a stored fingerprint field."""
    return fingerprint(batch.get("scope"), batch.get("postings") or [], batch.get("batch_index"),
                       batch.get("batch_count"))
