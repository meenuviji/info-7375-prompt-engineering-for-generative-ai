"""PLAN §1 step 1: load day-1 memory (version 1) from data/day1/ only (REVIEW R2).

Stops (PLAN §2 row 1, §4):
- MEMORY_EXISTS if memory/seen_postings.json already exists (O17; REVIEW R10);
- SHA_MISMATCH if sha256(data/day1/<body_file>) != SOURCE.json response_sha256 (O18);
- CHECK_FAILED if the body fails structural validation or the parsed id count differs
  from the ledger job count (E1).
Otherwise writes version 1 through the versioned store with expected_version 0.
Every action is appended to runs/day1_load/trace.jsonl.
"""

import hashlib
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

from . import memory
from .store import memory_store

ROOT = Path(__file__).resolve().parent.parent
WRITER = "load_day1"

EXIT_OK = 0
EXIT_STOPPED = 1


class Trace:
    def __init__(self, path: Path):
        self.path = path
        self.invocation = uuid.uuid4().hex
        path.parent.mkdir(parents=True, exist_ok=True)

    def __call__(self, event: str, **fields) -> None:
        rec = {"time": datetime.now(timezone.utc).isoformat(timespec="microseconds"),
               "invocation": self.invocation, "step": "1", "event": event, **fields}
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec) + "\n")


def load_day1(root=ROOT, out=print) -> int:
    root = Path(root)
    day1 = root / "data" / "day1"
    store = memory_store(root)
    trace = Trace(root / "runs" / "day1_load" / "trace.jsonl")
    rel = lambda p: str(Path(p).relative_to(root))  # noqa: E731
    trace("start", memory_path=rel(store.path), day1_dir=rel(day1))

    def stop(code: str, **detail) -> int:
        trace("stop", reason_code=code, **detail)
        out(f"STOP {code}: " + "; ".join(f"{k}={v}" for k, v in detail.items()))
        return EXIT_STOPPED

    if store.path.exists():
        return stop("MEMORY_EXISTS", path=rel(store.path), version_found=store.version())
    trace("check", check="memory_absent", result="pass")

    source_path = day1 / "SOURCE.json"
    source = json.loads(source_path.read_text(encoding="utf-8"))
    body_path = day1 / source["body_file"]
    if not body_path.exists():
        return stop("SHA_MISMATCH", file=rel(body_path), expected=source["response_sha256"], found="file missing")
    body = body_path.read_bytes()
    found_sha = hashlib.sha256(body).hexdigest()
    out(f"SOURCE.json response_sha256: {source['response_sha256']}")
    out(f"sha256({rel(body_path)}): {found_sha}")
    if found_sha != source["response_sha256"]:
        return stop("SHA_MISMATCH", file=rel(body_path), expected=source["response_sha256"], found=found_sha)
    trace("check", check="day1_sha256", result="pass", file=rel(body_path), sha256=found_sha)

    try:
        ids = memory.greenhouse_ids(body)
    except (ValueError, KeyError, json.JSONDecodeError) as e:
        return stop("CHECK_FAILED", check="day1_structure", error=str(e))
    if len(ids) != source["ledger_job_count"]:
        return stop("CHECK_FAILED", check="day1_id_count", ids=len(ids), ledger_job_count=source["ledger_job_count"])
    trace("check", check="day1_structure_and_count", result="pass", ids=len(ids),
          ledger_job_count=source["ledger_job_count"])

    state = memory.build_day1_state(ids, source, rel(body_path))
    version = store.write(0, state, WRITER)
    trace("write", file=rel(store.path), expected_version=0, new_version=version,
          snapshot=rel(store.snapshot_path(version)), posting_count=len(ids))
    out(f"wrote {rel(store.path)} version {version}: {len(ids)} posting ids, provenance "
        f"{memory.DAY1_KIND}, ledger_timestamp {source['ledger_timestamp']}")
    trace("end", result="ok")
    return EXIT_OK
