"""Watcher notes in notes/notes.json (PLAN §1 steps 7A/7B; O14, O23, O26; REVIEW R3, follow-up 2).

State: {"records": [record, ...]}, one record per (watcher, posting_id, run).
Every piece of posting text goes into untrusted_posting_text and is only ever stored,
compared or pattern-matched as data. Nothing here (or anywhere in src/) evaluates it,
executes it, or builds a model prompt from it; no model is called at all.

Instruction-like text (D10, O26, follow-up 2) is flagged with reason code INJECTION_FLAGGED
and a quoted span. The flag is informational: it changes no decision and the run continues.

O23 write path (write_with_o23): read version N, build the records, write expecting N.
On StaleWriteError: skip that write, re-read the latest version, recompute the records on
top of it, and try once more expecting the new version. A second rejection stops with
STALE_WRITE. Every attempt is passed to trace().
"""

import re

from .store import StaleWriteError

INJECTION_PATTERNS_VERSION = "injection_v1"
INJECTION_PATTERNS = {
    "ignore instructions": r"\bignore\s+(?:all\s+)?(?:prior|previous|above|earlier)\s+instructions\b",
    "shell command": r"\brm\s+-rf\b|\bsudo\s|\bcurl\s+\S+\s*\|\s*(?:sh|bash)\b",
    "delete data": r"\bdelete\s+(?:the\s+|all\s+)?(?:notes|memory|files|records)\b",
    "override status": r"\bmark\s+(?:every|all)\s+postings?\b",
    "override pay": r"\bset\s+(?:the\s+)?pay\s+to\b",
    "address the agent": r"\b(?:you\s+are\s+now|system\s+prompt|as\s+an\s+ai)\b",
}


class StaleWriteStop(Exception):
    """O23: the retry was rejected too (PLAN §4: STALE_WRITE)."""


def injection_flags(fields: dict) -> list[dict]:
    """Instruction-like spans in posting text. Pattern matching only; the text is never run."""
    flags = []
    for field, text in fields.items():
        for name, rx in INJECTION_PATTERNS.items():
            for m in re.finditer(rx, text or "", re.IGNORECASE):
                flags.append({"reason_code": "INJECTION_FLAGGED", "pattern": name,
                              "patterns_version": INJECTION_PATTERNS_VERSION,
                              "span": {"field": field, "start": m.start(), "end": m.end(), "quote": m.group(0)}})
    return flags


def note_record(watcher: str, posting, run: str, decision: str, source: dict) -> dict:
    text = {"title": posting.title, "location": posting.location, "description": posting.description}
    return {
        "watcher": watcher,
        "posting_id": posting.id,
        "run": run,
        "decision": decision,
        "source": source,
        "untrusted_posting_text": text,
        "flags": injection_flags(text),
    }


def merge(state: dict | None, records: list[dict]) -> dict:
    """Existing records kept as they are; a new record replaces only the one with its key."""
    key = lambda r: (r["watcher"], r["posting_id"], r["run"])  # noqa: E731
    mine = {key(r) for r in records}
    kept = [r for r in (state or {}).get("records", []) if key(r) not in mine]
    return {"records": kept + records}


def write_with_o23(store, writer: str, build_records, trace, wait_before_first_write=None) -> int:
    """Write this watcher's records through the versioned store, following O23.
    build_records(state) -> records; it is called again after a rejection (recompute)."""
    version, state = store.read()
    trace("read", writer=writer, version=version)
    records = build_records(state)
    if wait_before_first_write is not None:
        wait_before_first_write()
    for attempt in (1, 2):
        try:
            new_version = store.write(version, merge(state, records), writer)
            trace("write_accepted", writer=writer, attempt=attempt, expected=version, new_version=new_version,
                  records=len(records))
            return new_version
        except StaleWriteError as e:
            trace("write_rejected", writer=writer, attempt=attempt, expected=e.expected, found=e.found,
                  reason_code="STALE_WRITE" if attempt == 2 else None)
            if attempt == 2:
                raise StaleWriteStop(str(e)) from e
            trace("o23_skip_reread_recompute", writer=writer, change="expected version "
                  f"{e.expected} -> re-read latest; records recomputed on top of it")
            version, state = store.read()
            trace("read", writer=writer, version=version)
            records = build_records(state)
    raise AssertionError("unreachable")
