"""PLAN steps 7A/7B (REVIEW R3): Watchers A and B write day-1 notes as two OS processes.

Each child process loads the day-1 postings (data/day1/, seeded_js2_raw), decides them with
its own watcher, reads notes/notes.json (version N), waits at a barrier until the other
process has read too, then writes through src/store.py with expected version N. The store's
lock lets exactly one write in; the other gets StaleWriteError and follows O23
(src/notes.write_with_o23). Every step is appended to the trace file by both processes.
"""

import fcntl
import json
import multiprocessing as mp
import os
import queue
from datetime import datetime, timezone
from pathlib import Path

from . import memory, notes, watcher_a, watcher_b
from .postings import load_postings
from .store import VersionedStore

WATCHERS = ("A", "B")


def make_trace(trace_path: Path, run_id: str, watcher: str):
    trace_path = Path(trace_path)
    trace_path.parent.mkdir(parents=True, exist_ok=True)

    def trace(event, **fields):
        rec = {"time": datetime.now(timezone.utc).isoformat(timespec="microseconds"), "run": run_id,
               "watcher": watcher, "pid": os.getpid(), "event": event, **fields}
        with open(trace_path, "a", encoding="utf-8") as f:
            fcntl.flock(f.fileno(), fcntl.LOCK_EX)
            f.write(json.dumps(rec) + "\n")
            fcntl.flock(f.fileno(), fcntl.LOCK_UN)
    return trace


def day1_inputs(day1_dir: Path):
    day1_dir = Path(day1_dir)
    source_json = json.loads((day1_dir / "SOURCE.json").read_text(encoding="utf-8"))
    source = memory.day1_source(source_json, f"data/day1/{source_json['body_file']}")
    postings, _ = load_postings(day1_dir, keep_missing_title=True)
    return postings, source


def decide(watcher: str, posting) -> str:
    if watcher == "A":
        return watcher_a.evaluate(posting)["decision"]
    return watcher_b.evaluate(posting).decision


def child(watcher, notes_path, rejections_log, trace_path, day1_dir, run_id, barrier, results, source=None):
    """day1_dir: a folder holding the listing body (data/day1/ or runs/<run_id>/raw/).
    source: the provenance for every note; None means day 1 (seeded_js2_raw, from SOURCE.json)."""
    trace = make_trace(trace_path, run_id, watcher)
    try:
        if watcher == "A":
            watcher_a.require_filter_md()
        else:
            watcher_b.require_rubric()
        if source is None:
            postings, source = day1_inputs(day1_dir)
        else:
            postings, _ = load_postings(Path(day1_dir), keep_missing_title=True)
        trace("start", inputs=f"{source['kind']} {day1_dir}", postings=len(postings))
        store = VersionedStore(notes_path, rejections_log)

        def build(_state):
            return [notes.note_record(f"watcher_{watcher}", p, run_id, decide(watcher, p), source) for p in postings]

        version = notes.write_with_o23(store, f"watcher_{watcher}", build, trace,
                                       wait_before_first_write=lambda: barrier.wait(timeout=60))
        results.put((watcher, "accepted", version))
    except notes.StaleWriteStop as e:
        trace("stop", reason_code="STALE_WRITE", detail=str(e))
        results.put((watcher, "STALE_WRITE", None))
    except Exception as e:  # reported, never swallowed silently
        trace("error", detail=repr(e))
        results.put((watcher, "error", repr(e)))


def run_contention(notes_path, rejections_log, trace_path, day1_dir, run_id, source=None) -> dict:
    ctx = mp.get_context("spawn")
    barrier, results = ctx.Barrier(len(WATCHERS)), ctx.Queue()
    procs = {w: ctx.Process(target=child, args=(w, str(notes_path), str(rejections_log), str(trace_path),
                                                 str(day1_dir), run_id, barrier, results, source),
                            name=f"watcher_{w}")
             for w in WATCHERS}
    for p in procs.values():
        p.start()
    outcomes = {}
    while len(outcomes) < len(WATCHERS):
        try:
            w, status, detail = results.get(timeout=1)
            outcomes[w] = {"status": status, "detail": detail}
        except queue.Empty:
            if not any(p.is_alive() for p in procs.values()) and results.empty():
                for w in WATCHERS:  # a child died without reporting (e.g. it could not start)
                    outcomes.setdefault(w, {"status": "error", "detail": "process exited without a result"})
    for w, p in procs.items():
        p.join(timeout=60)
        outcomes[w]["pid"] = p.pid
        outcomes[w]["exitcode"] = p.exitcode
    return outcomes


def read_trace(trace_path: Path, run_id: str) -> list[dict]:
    return [r for r in (json.loads(x) for x in Path(trace_path).read_text(encoding="utf-8").splitlines() if x)
            if r["run"] == run_id]
