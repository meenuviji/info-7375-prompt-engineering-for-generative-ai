"""One-time setup (PLAN §1, REVIEW R2): copy the day-1 datadog body out of JS2.

This is the only code in JS4 that reads ../js2-loop-tools-diff. It reads (never writes):
- the raw body of JS2 run 20261110T203921572430Z for datadog (O3, O5), and
- that run's ledger entry in output/states/datadog.json (run_id, timestamp, response_sha256).

It writes data/day1/<same file name> and data/day1/SOURCE.json, then verifies
sha256(copied file) == ledger response_sha256 and prints both. It refuses to run if
data/day1/ already holds either file, so the copy is never silently redone.

Usage: .venv/bin/python scripts/setup_day1.py
"""

import hashlib
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
JS2 = ROOT.parent / "js2-loop-tools-diff"
RUN_ID = "20261110T203921572430Z"   # O3
BOARD = "datadog"                   # O5
BODY_NAME = f"greenhouse_{BOARD}_attempt1.body"
SOURCE_BODY = JS2 / "output" / "raw" / RUN_ID / BODY_NAME
SOURCE_LEDGER = JS2 / "output" / "states" / f"{BOARD}.json"
DAY1 = ROOT / "data" / "day1"


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    dest_body = DAY1 / BODY_NAME
    dest_source = DAY1 / "SOURCE.json"
    if dest_body.exists() or dest_source.exists():
        print(f"REFUSED: {DAY1.relative_to(ROOT)} already set up; the one-time copy is not redone.")
        return 1

    ledger = json.loads(SOURCE_LEDGER.read_text(encoding="utf-8"))
    entries = [e for e in ledger["ledger"] if e["run_id"] == RUN_ID]
    if len(entries) != 1:
        print(f"REFUSED: expected exactly one ledger entry for run {RUN_ID}, found {len(entries)}")
        return 1
    entry = entries[0]

    DAY1.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(SOURCE_BODY, dest_body)
    copied_sha = sha256_file(dest_body)

    source = {
        "run_id": entry["run_id"],
        "board": BOARD,
        "provider": ledger["provider"],
        "ledger_timestamp": entry["timestamp"],
        "response_sha256": entry["response_sha256"],
        "ledger_job_count": entry["job_count"],
        "source_path": str(SOURCE_BODY.relative_to(ROOT.parent)),
        "ledger_path": str(SOURCE_LEDGER.relative_to(ROOT.parent)),
        "body_file": BODY_NAME,
        "bytes": dest_body.stat().st_size,
        "request_time": "unknown",
        "date_header": None,
        "evidence_note": "Time is the JS2 ledger timestamp (when JS2 wrote its ledger entry), "
                         "not an HTTP request time; the saved body has no HTTP Date header (R§2, REVIEW R12).",
    }
    dest_source.write_text(json.dumps(source, indent=2) + "\n", encoding="utf-8")

    print(f"source body:      {source['source_path']}")
    print(f"ledger entry:     {source['ledger_path']} run_id={entry['run_id']} timestamp={entry['timestamp']}")
    print(f"copied to:        {dest_body.relative_to(ROOT)} ({source['bytes']} bytes)")
    print(f"ledger sha256:    {entry['response_sha256']}")
    print(f"copied sha256:    {copied_sha}")
    if copied_sha != entry["response_sha256"]:
        print("RESULT: SHA_MISMATCH: the copy does not match the ledger")
        return 1
    print("RESULT: match")
    return 0


if __name__ == "__main__":
    sys.exit(main())
