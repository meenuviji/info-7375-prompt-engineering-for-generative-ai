"""PLAN steps 7A/7B (REVIEW R3): two watcher processes write day-1 notes to notes/notes.json.

Usage: .venv/bin/python scripts/run_notes_contention.py
Trace: runs/C_notes_contention/trace.jsonl. Exit 0 if exactly one first write was accepted
and the other watcher was rejected and then followed O23; 1 otherwise.
"""

import json
import sys
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.contention import read_trace, run_contention  # noqa: E402
from src.store import notes_store  # noqa: E402

TRACE = ROOT / "runs" / "C_notes_contention" / "trace.jsonl"


def main() -> int:
    store = notes_store(ROOT)
    run_id = "C_notes_" + uuid.uuid4().hex[:8]
    before, _ = store.read()
    print(f"run {run_id}: inputs day-1 data/day1/ (seeded_js2_raw); notes file {store.path.relative_to(ROOT)} "
          f"at version {before} before the run")
    outcomes = run_contention(store.path, store.rejections_log, TRACE, ROOT / "data" / "day1", run_id)
    events = read_trace(TRACE, run_id)
    print(f"trace: {TRACE.relative_to(ROOT)} ({len(events)} events for this run)")
    for e in events:
        fields = {k: v for k, v in e.items() if k not in ("time", "run", "watcher", "pid", "event")}
        print(f"  {e['time']}  watcher {e['watcher']} pid {e['pid']}  {e['event']:26} {json.dumps(fields)}")

    first = [e for e in events if e["event"].startswith("write_") and e["attempt"] == 1]
    accepted_first = [e["watcher"] for e in first if e["event"] == "write_accepted"]
    rejected_first = [e["watcher"] for e in first if e["event"] == "write_rejected"]
    reads = [e["version"] for e in events if e["event"] == "read"]
    after, state = store.read()
    by_watcher = {}
    for r in state["records"]:
        if r["run"] == run_id:
            by_watcher[r["watcher"]] = by_watcher.get(r["watcher"], 0) + 1
    print(f"both first reads saw version: {reads[:2]}")
    print(f"first write accepted: {accepted_first}; first write rejected: {rejected_first}")
    for w, o in sorted(outcomes.items()):
        print(f"watcher {w}: pid {o['pid']}, exit code {o['exitcode']}, outcome {o['status']} {o['detail']}")
    print(f"notes file version after: {after}; records from this run per watcher: {by_watcher}")
    ok = (len(accepted_first) == 1 and len(rejected_first) == 1 and len(set(reads[:2])) == 1
          and all(o["exitcode"] == 0 for o in outcomes.values()))
    print(f"RESULT: {'exactly one first write accepted; the loser followed O23' if ok else 'UNEXPECTED: see above'}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
