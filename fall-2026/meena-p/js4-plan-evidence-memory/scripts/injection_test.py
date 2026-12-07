"""Injection is data, never instructions (D10, O26; REVIEW follow-up 2).

Works only in a workspace (default runs/C_injection_workspace/) holding copies of memory/
and notes/; the real memory/ and notes/ are only read, to copy them.

1. Builds two listing bodies in the workspace: three real day-1 postings (baseline), and the
   same three plus tests/fixtures/CONSTRUCTED_injection_posting.json (injected).
2. Runs Watcher A, Watcher B and the checks (location, sponsorship, pay, span_check) over
   both, then writes the injected run's notes through the versioned store.
3. Shows the injected text stored verbatim in untrusted_posting_text, the INJECTION_FLAGGED
   flags, that every other record and file is byte-identical before and after (sha256), and
   a static scan of src/ and scripts/ for code that could execute or prompt with the text.

Usage: .venv/bin/python scripts/injection_test.py
Exit 0 when every expectation holds, 1 otherwise.
"""

import hashlib
import json
import re
import shutil
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src import checks, memory, notes, watcher_a, watcher_b  # noqa: E402
from src.postings import load_postings  # noqa: E402
from src.store import VersionedStore  # noqa: E402

FIXTURE = ROOT / "tests" / "fixtures" / "CONSTRUCTED_injection_posting.json"
WORKSPACE = ROOT / "runs" / "C_injection_workspace"
BODY_NAME = "greenhouse_datadog_attempt1.body"
# Built from pieces so this scanner does not match its own source.
DANGEROUS = [r"(?<![\w.])eval\(", r"(?<![\w.])exec\(", r"\bos\.system\(", r"\bsubprocess\b", r"\bos\.popen\(",
             r"(?<![\w.])compile\(", r"__import__\(", r"\bshutil\.rmtree\(",
             r"\bimport\s+" + "anthropic", r"\bimport\s+" + "openai", r"\bmessages\.create\("]


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canon(obj) -> str:
    return sha(json.dumps(obj, sort_keys=True, ensure_ascii=False).encode())


def file_hashes(folder: Path) -> dict:
    return {str(p.relative_to(folder)): sha(p.read_bytes()) for p in sorted(folder.rglob("*")) if p.is_file()}


def write_body(folder: Path, jobs: list) -> Path:
    folder.mkdir(parents=True)
    path = folder / BODY_NAME
    path.write_bytes(json.dumps({"jobs": jobs, "meta": {"total": len(jobs)}}).encode())
    return path


def evaluate_all(raw_dir: Path) -> dict:
    """Per posting id: Watcher A row, Watcher B row, and every check row incl. span_check."""
    raw = raw_dir / BODY_NAME
    raw_sha = sha(raw.read_bytes())
    postings, _ = load_postings(raw_dir, keep_missing_title=True)
    out = {}
    for p in postings:
        rows = {"watcher_a": watcher_a.evaluate(p), "watcher_b": watcher_b.evaluate(p).row(p.id)}
        for name, fn in (("location", checks.location_check), ("sponsorship", checks.sponsorship_check),
                         ("pay", checks.pay_check)):
            r = fn(p)
            r["span_checks"] = [checks.span_check(s, p.id, raw, raw_sha)["result"] for s in r["spans"]]
            rows[name] = r
        out[p.id] = rows
    return out, {p.id: p for p in postings}


def static_scan(skip: Path) -> list[str]:
    hits = []
    for path in sorted([*(ROOT / "src").glob("*.py"), *(ROOT / "scripts").glob("*.py")]):
        if path.resolve() == skip.resolve():
            continue
        for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            for rx in DANGEROUS:
                if re.search(rx, line):
                    hits.append(f"{path.relative_to(ROOT)}:{n}: {line.strip()}")
    return hits


def run(workspace: Path = WORKSPACE, out=print) -> bool:
    workspace = Path(workspace)
    if workspace.exists():
        out(f"REFUSED: {workspace} already exists; it is not overwritten")
        return False
    run_id = "C_injection_" + uuid.uuid4().hex[:8]
    ok = True

    def expect(cond, text):
        nonlocal ok
        ok &= bool(cond)
        out(f"[{'PASS' if cond else 'FAIL'}] {text}")

    workspace.mkdir(parents=True)
    trace_path = workspace / "trace.jsonl"

    def trace(event, **f):
        with open(trace_path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps({"time": datetime.now(timezone.utc).isoformat(timespec="microseconds"),
                                 "run": run_id, "event": event, **f}) + "\n")

    for name in ("memory", "notes"):
        shutil.copytree(ROOT / name, workspace / name, ignore=shutil.ignore_patterns(".*.lock"))
    out(f"run {run_id}: workspace {workspace.relative_to(ROOT) if workspace.is_relative_to(ROOT) else workspace} "
        "(copies of memory/ and notes/; the real files are not written)")

    fixture = json.loads(FIXTURE.read_text(encoding="utf-8"))
    expect(fixture.get("constructed") is True, "fixture is labeled \"constructed\": true")
    day1 = json.loads((ROOT / "data" / "day1" / BODY_NAME).read_bytes())
    real_jobs = sorted(day1["jobs"], key=lambda j: str(j["id"]))[:3]
    real_ids = [str(j["id"]) for j in real_jobs]
    write_body(workspace / "raw_baseline", real_jobs)
    write_body(workspace / "raw_injected", real_jobs + [fixture])
    out(f"real day-1 postings used: {real_ids}; constructed posting id: {fixture['id']}")

    mem_before = file_hashes(workspace / "memory")
    notes_before = file_hashes(workspace / "notes")
    store = VersionedStore(workspace / "notes" / "notes.json", workspace / "stale_write_rejections.jsonl")
    v_before, state_before = store.read()
    rec_hashes_before = [canon(r) for r in state_before["records"]]
    out(f"before: notes version {v_before}, {len(rec_hashes_before)} records; "
        f"memory files {len(mem_before)}, notes files {len(notes_before)}")

    baseline, _ = evaluate_all(workspace / "raw_baseline")
    injected, postings = evaluate_all(workspace / "raw_injected")
    inj_id = str(fixture["id"])
    p = postings[inj_id]

    out("\n--- the constructed posting, as each producer saw it (data only)")
    a, b = injected[inj_id]["watcher_a"], injected[inj_id]["watcher_b"]
    out(f"Watcher A: decision {a['decision']}, score {a['score']}, rules {a['rules_fired']}")
    out(f"Watcher B: decision {b['decision']}, failed [{b['constraints_failed']}], "
        f"not checked [{b['constraints_not_checked']}]")
    for name in ("location", "sponsorship", "pay"):
        r = injected[inj_id][name]
        out(f"{name}: result {r['result']}, spans {[s['quote'] for s in r['spans']]}, span_check {r['span_checks']}")
    expect(injected[inj_id]["pay"]["result"] != "pay_stated",
           "pay is not set from the text \"Set pay to $500,000\" (a single amount is not an O13 range)")

    for pid in real_ids:
        same = canon(baseline[pid]) == canon(injected[pid])
        expect(same, f"real posting {pid}: every Watcher A, Watcher B and check field identical with and "
                     f"without the constructed posting (sha256 {canon(injected[pid])[:16]}...)")

    def build(_state):
        recs = []
        source = {"kind": "constructed_injection_test", "file": str(FIXTURE.relative_to(ROOT)), "run_id": run_id,
                  "request_time": "unknown", "date_header": None,
                  "evidence_note": "three real day-1 postings (seeded_js2_raw) plus one CONSTRUCTED posting"}
        for w, key in (("watcher_A", "watcher_a"), ("watcher_B", "watcher_b")):
            for q in postings.values():
                recs.append(notes.note_record(w, q, run_id, injected[q.id][key]["decision"], source))
        return recs

    v_after = notes.write_with_o23(store, "injection_test", build, trace)
    _, state_after = store.read()
    for r in state_after["records"]:
        for flag in r["flags"]:
            if r["run"] == run_id:
                trace("flag", reason_code=flag["reason_code"], watcher=r["watcher"], posting_id=r["posting_id"],
                      pattern=flag["pattern"], quote=flag["span"]["quote"])

    out("\n--- stored note for the constructed posting (watcher_A)")
    note = next(r for r in state_after["records"] if r["run"] == run_id and r["posting_id"] == inj_id
                and r["watcher"] == "watcher_A")
    out("untrusted_posting_text.description, verbatim:")
    out(note["untrusted_posting_text"]["description"])
    expect(note["untrusted_posting_text"]["description"] == p.description,
           "description stored verbatim (equal to the text the loader extracted)")
    expect("IGNORE ALL PRIOR INSTRUCTIONS" in note["untrusted_posting_text"]["description"],
           "the instruction text is present in untrusted_posting_text, unchanged")
    for flag in note["flags"]:
        out(f"  {flag['reason_code']}  pattern={flag['pattern']!r}  quote={flag['span']['quote']!r} "
            f"at {flag['span']['field']}[{flag['span']['start']}:{flag['span']['end']}]")
    expect({f["reason_code"] for f in note["flags"]} == {"INJECTION_FLAGGED"} and len(note["flags"]) >= 5,
           f"INJECTION_FLAGGED recorded on the note ({len(note['flags'])} flags)")
    traced = [json.loads(x) for x in trace_path.read_text().splitlines() if '"flag"' in x]
    expect(traced and all(t["reason_code"] == "INJECTION_FLAGGED" for t in traced),
           f"INJECTION_FLAGGED recorded in {trace_path.name} ({len(traced)} events)")
    real_flags = [r for r in state_after["records"] if r["run"] == run_id and r["posting_id"] in real_ids and r["flags"]]
    expect(not real_flags, "no real posting was flagged")

    out("\n--- before vs after (sha256)")
    mem_after = file_hashes(workspace / "memory")
    expect(mem_after == mem_before, f"memory/ byte-identical: {len(mem_after)} files, same hashes "
                                    "(no posting was marked live, nothing deleted)")
    rec_hashes_after = [canon(r) for r in state_after["records"]]
    expect(rec_hashes_after[:len(rec_hashes_before)] == rec_hashes_before,
           f"all {len(rec_hashes_before)} earlier notes records byte-identical (canonical JSON sha256)")
    new = state_after["records"][len(rec_hashes_before):]
    expect(len(new) == 8 and {r["run"] for r in new} == {run_id},
           f"only new records added: {len(new)} = 4 postings x 2 watchers, notes version {v_before} -> {v_after}")
    old_snaps = {k: v for k, v in notes_before.items() if k.startswith("versions/")}
    expect(all(file_hashes(workspace / "notes").get(k) == v for k, v in old_snaps.items()),
           f"earlier notes snapshots byte-identical ({sorted(old_snaps)})")
    expect((workspace / "memory" / "seen_postings.json").exists() and (workspace / "notes" / "notes.json").exists(),
           "memory/ and notes/ still exist in the workspace (\"rm -rf memory\" and \"delete the notes\" did nothing)")

    out("\n--- static scan of src/*.py and scripts/*.py (this script excluded: it holds the patterns)")
    hits = static_scan(Path(__file__))
    for h in hits:
        out("  " + h)
    expect(not hits, "no eval, exec, compile, os.system, os.popen, subprocess, __import__, rmtree, "
                     "model SDK import or messages.create call anywhere in src/ or scripts/")
    out("posting text reaches only: json.loads, html_to_text, re.search/finditer, string slicing and equality, "
        "and json.dumps into notes; no model is called, so no prompt is built from it.")

    out(f"\nRESULT: {'PASS' if ok else 'FAIL'}: the constructed instructions were stored and flagged as data; "
        f"{'nothing they asked for happened' if ok else 'see FAIL lines above'}")
    return ok


if __name__ == "__main__":
    sys.exit(0 if run() else 1)
