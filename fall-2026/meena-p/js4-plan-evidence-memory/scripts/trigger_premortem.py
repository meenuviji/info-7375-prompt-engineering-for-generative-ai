"""Trigger the PREMORTEM.md prediction on purpose, in a workspace (never the real memory/).

PREMORTEM.md: "Advance memory/seen_postings.json ... through a normal commit to version N+1
with a distinct record, overwrite the file on disk with a saved snapshot from version N, and
run a follow-up write expecting version N to see whether it succeeds and drops the N+1 record."

Steps (src/store.py is used exactly as it is; nothing in it is changed):
  setup  copy memory/ to <ws>/memory/; copy <ws>/memory/versions/ to <ws>/versions_backup/
  (a)    write version N+1 through the store, with a distinct marker record
         (then copy versions/v<N+1>.json to versions_backup/, since the backup made in setup
         was taken before v<N+1> existed)
  (b)    overwrite <ws>/memory/seen_postings.json with versions/v<N>.json (a file restore)
  (c)    write through the store expecting version N
  (d)    report from the files: was (c) accepted, is the marker missing, was v<N+1>.json overwritten

Usage: .venv/bin/python scripts/trigger_premortem.py   (workspace: runs/C_premortem_workspace/)
"""

import copy
import hashlib
import json
import shutil
import sys
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.store import StaleWriteError, VersionedStore  # noqa: E402

WORKSPACE = ROOT / "runs" / "C_premortem_workspace"


def sha(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def doc(path: Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def run(workspace: Path = WORKSPACE, source_memory: Path = ROOT / "memory", out=print) -> dict:
    ws = Path(workspace)
    if ws.exists():
        out(f"REFUSED: {ws} already exists; it is not overwritten")
        return {"refused": True}
    show = lambda p: str(Path(p).relative_to(ROOT)) if Path(p).is_relative_to(ROOT) else str(p)  # noqa: E731
    mem = ws / "memory"
    shutil.copytree(source_memory, mem, ignore=shutil.ignore_patterns(".*.lock"))
    shutil.copytree(mem / "versions", ws / "versions_backup")
    store = VersionedStore(mem / "seen_postings.json", ws / "stale_write_rejections.jsonl")
    n, state = store.read()
    out(f"setup: copied {show(source_memory)} to {show(mem)}; versions/ backed up to {show(ws / 'versions_backup')} "
        f"({sorted(p.name for p in (ws / 'versions_backup').iterdir())})")
    out(f"setup: version on disk N = {n}; sha256(seen_postings.json) = {sha(store.path)}")

    marker_id = f"PREMORTEM_MARKER_{uuid.uuid4().hex[:8]}"
    state_a = copy.deepcopy(state)
    state_a["postings"][marker_id] = {"premortem_marker": True,
                                      "note": f"distinct record written at version {n + 1} by step (a)"}
    v_a = store.write(n, state_a, "premortem_step_a")
    snap = store.snapshot_path(v_a)
    backup_snap = ws / "versions_backup" / f"v{v_a}_after_step_a.json"
    shutil.copyfile(snap, backup_snap)
    out(f"(a) wrote version {v_a} through the store (expected {n}) with marker record {marker_id!r}; "
        f"sha256(versions/v{v_a}.json) = {sha(snap)}; copied to {show(backup_snap)}")

    shutil.copyfile(store.snapshot_path(n), store.path)
    out(f"(b) overwrote seen_postings.json with versions/v{n}.json (file restore, not through the store); "
        f"version on disk now {doc(store.path)['version']}; sha256 = {sha(store.path)}")

    _, restored = store.read()
    state_c = copy.deepcopy(restored)
    state_c["postings"]["PREMORTEM_STEP_C"] = {"note": "written by step (c) expecting the restored version"}
    try:
        v_c = store.write(n, state_c, "premortem_step_c")
        c_result = f"accepted as version {v_c}"
        accepted = True
    except StaleWriteError as e:
        c_result = f"rejected: {e}"
        accepted = False
    out(f"(c) store.write(expected_version={n}) -> {c_result}")

    out("(d) evidence, read back from the files:")
    final = doc(store.path)
    marker_now = marker_id in final["state"]["postings"]
    in_backup = marker_id in doc(backup_snap)["state"]["postings"]
    snap_now = sha(snap)
    overwritten = snap_now != sha(backup_snap)
    rejections = (ws / "stale_write_rejections.jsonl")
    n_rejections = len(rejections.read_text().splitlines()) if rejections.exists() else 0
    vn_untouched = sha(store.snapshot_path(n)) == sha(ws / "versions_backup" / f"v{n}.json")
    out(f"    seen_postings.json: version {final['version']}, writer {final['writer']!r}")
    out(f"    (c) accepted: {accepted}; entries in stale_write_rejections.jsonl: {n_rejections}")
    out(f"    marker {marker_id!r} in seen_postings.json now: {marker_now}; in the v{v_a} backup from step (a): {in_backup}")
    out(f"    versions/v{v_a}.json sha256 now {snap_now}; backup {sha(backup_snap)}; overwritten: {overwritten}")
    out(f"    marker in versions/v{v_a}.json now: {marker_id in doc(snap)['state']['postings']}")
    out(f"    versions/v{n}.json unchanged against versions_backup/v{n}.json: {vn_untouched}")
    held = accepted and not marker_now and in_backup
    evidence = (f"the write expecting version {n} after the restore was {'accepted' if accepted else 'rejected'}, "
                f"the version-{v_a} marker record is {'missing from' if not marker_now else 'still in'} "
                f"seen_postings.json, and versions/v{v_a}.json was {'overwritten' if overwritten else 'not overwritten'} "
                f"(only versions_backup/{backup_snap.name} still holds the marker).")
    out(f"PREMORTEM prediction {'held' if held else 'failed'}: {evidence}")
    return {"accepted": accepted, "marker_missing": not marker_now, "snapshot_overwritten": overwritten,
            "held": held, "n": n, "marker": marker_id}


if __name__ == "__main__":
    result = run()
    sys.exit(0 if not result.get("refused") else 1)
