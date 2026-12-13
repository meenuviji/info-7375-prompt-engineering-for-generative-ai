"""One versioned compare-and-swap store for memory/seen_postings.json and notes/notes.json.

PLAN §1 steps 6, 7A, 7B; §2 rows 6 and 7A/7B; D8, O23; REVIEW R3.

File format: {"version": N, "writer": ..., "written_at": ..., "state": {...}}.
A missing file is version 0, so the first write uses expected_version=0 and makes version 1.

write(expected_version, new_state, writer):
- takes an exclusive fcntl.flock on <dir>/.<name>.lock (a separate lock file, because
  os.replace swaps the data file's inode), so two processes cannot interleave
  read-compare-write;
- if the version on disk != expected_version: appends {time, file, writer, expected, found}
  to the rejections log (runs/stale_write_rejections.jsonl), changes nothing else, and
  raises StaleWriteError;
- otherwise writes version found+1 through a temp file + os.replace, after first writing
  the same bytes to <dir>/versions/v<N>.json (also temp file + os.replace).

Deliberately NOT here (PREMORTEM.md): no hash chain, lineage, history digest or any other
rollback detection. The only check is "version on disk == expected_version". If an older
copy of the data file is restored on disk, the store accepts writes against the restored
version, and the next accepted write replaces versions/v<N+1>.json. That prediction is
tested later; do not add detection here.

`time` and `written_at` are system-clock times of the write itself (when the store acted).
They are never used as evidence about a posting (D5).
"""

import fcntl
import json
import os
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_REJECTIONS_LOG = ROOT / "runs" / "stale_write_rejections.jsonl"


class StaleWriteError(Exception):
    """The version on disk was not the version the writer expected (PLAN §4: STALE_WRITE)."""

    def __init__(self, file: str, writer: str, expected: int, found: int):
        super().__init__(f"STALE_WRITE: {file}: writer {writer!r} expected version {expected}, found {found}")
        self.file = file
        self.writer = writer
        self.expected = expected
        self.found = found


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def _replace_atomic(path: Path, data: bytes) -> None:
    tmp = path.with_name(f".{path.name}.tmp-{os.getpid()}")
    with open(tmp, "wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


class VersionedStore:
    def __init__(self, path, rejections_log=None):
        self.path = Path(path)
        self.lock_path = self.path.with_name(f".{self.path.name}.lock")
        self.versions_dir = self.path.parent / "versions"
        self.rejections_log = Path(rejections_log) if rejections_log is not None else DEFAULT_REJECTIONS_LOG

    def _label(self) -> str:
        try:
            return str(self.path.relative_to(ROOT))
        except ValueError:
            return str(self.path)

    @contextmanager
    def _locked(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.lock_path, "a") as lock:
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(lock.fileno(), fcntl.LOCK_UN)

    def _read_doc(self) -> dict | None:
        if not self.path.exists():
            return None
        return json.loads(self.path.read_text(encoding="utf-8"))

    def read(self) -> tuple[int, dict | None]:
        """(version on disk, state). (0, None) if the file does not exist yet."""
        doc = self._read_doc()
        return (0, None) if doc is None else (doc["version"], doc["state"])

    def version(self) -> int:
        return self.read()[0]

    def snapshot_path(self, version: int) -> Path:
        return self.versions_dir / f"v{version}.json"

    def write(self, expected_version: int, new_state: dict, writer: str) -> int:
        """Compare-and-swap. Returns the new version; raises StaleWriteError on a mismatch."""
        with self._locked():
            doc = self._read_doc()
            found = 0 if doc is None else doc["version"]
            if found != expected_version:
                self.rejections_log.parent.mkdir(parents=True, exist_ok=True)
                entry = {"time": _now(), "file": self._label(), "writer": writer,
                         "expected": expected_version, "found": found}
                with open(self.rejections_log, "a", encoding="utf-8") as log:
                    log.write(json.dumps(entry) + "\n")
                raise StaleWriteError(self._label(), writer, expected_version, found)

            new_version = found + 1
            data = (json.dumps({"version": new_version, "writer": writer, "written_at": _now(),
                                "state": new_state}, indent=2, sort_keys=True) + "\n").encode("utf-8")
            self.versions_dir.mkdir(parents=True, exist_ok=True)
            _replace_atomic(self.snapshot_path(new_version), data)
            _replace_atomic(self.path, data)
            return new_version


def memory_store(root=ROOT, rejections_log=None) -> VersionedStore:
    root = Path(root)
    return VersionedStore(root / "memory" / "seen_postings.json",
                          rejections_log or root / "runs" / "stale_write_rejections.jsonl")


def notes_store(root=ROOT, rejections_log=None) -> VersionedStore:
    root = Path(root)
    return VersionedStore(root / "notes" / "notes.json",
                          rejections_log or root / "runs" / "stale_write_rejections.jsonl")
