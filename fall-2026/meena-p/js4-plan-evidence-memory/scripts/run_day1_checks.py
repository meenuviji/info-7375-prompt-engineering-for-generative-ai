"""Offline day-1 run of Watchers A and B and the content checks (prompts/07_checks.md step 4).

Reads data/day1/ only (plus JS3 FILTER.md for its SHA-256, PLAN §1 step 3). No network.
Writes, and refuses to overwrite:
  runs/B_day1_filter_A.csv   Watcher A (filter_v3, amendment A1), every posting
  runs/B_day1_rubric_B.csv   Watcher B (rubric_B.md v1), every posting
  runs/B_day1_checks.jsonl   location, sponsorship, pay, and span_check rows, for the
                             postings kept by A or B
  runs/B_day1_trace.jsonl    what the run did
  runs/B_summary_day1.md     summary; its numbers come from this script's own counters,
                             and scripts/summary_recount.py recomputes them from the files

Usage: .venv/bin/python scripts/run_day1_checks.py
"""

import csv
import hashlib
import json
import sys
import uuid
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src import checks, watcher_a, watcher_b  # noqa: E402
from src.postings import load_postings  # noqa: E402

DAY1 = ROOT / "data" / "day1"
RUNS = ROOT / "runs"
OUT = {
    "filter_A": RUNS / "B_day1_filter_A.csv",
    "rubric_B": RUNS / "B_day1_rubric_B.csv",
    "checks": RUNS / "B_day1_checks.jsonl",
    "trace": RUNS / "B_day1_trace.jsonl",
    "summary": RUNS / "B_summary_day1.md",
}
RUBRIC_COLUMNS = ["id", "decision", "constraints_failed", "constraints_not_checked", "spans",
                  "absence_evidence", "rubric_version"]


def rel(p: Path) -> str:
    return str(Path(p).relative_to(ROOT))


def main() -> int:
    existing = [rel(p) for p in OUT.values() if p.exists()]
    if existing:
        print("REFUSED: outputs already exist, not overwritten: " + ", ".join(existing))
        return 1
    run_id = "B_day1_" + uuid.uuid4().hex[:8]
    trace_n = 0

    def trace(event, **fields):
        nonlocal trace_n
        trace_n += 1
        rec = {"time": datetime.now(timezone.utc).isoformat(timespec="microseconds"), "run": run_id,
               "event": event, **fields}
        with open(OUT["trace"], "a", encoding="utf-8") as f:
            f.write(json.dumps(rec) + "\n")

    source = json.loads((DAY1 / "SOURCE.json").read_text(encoding="utf-8"))
    raw_path = DAY1 / source["body_file"]
    raw_sha = hashlib.sha256(raw_path.read_bytes()).hexdigest()
    trace("start", raw=rel(raw_path), raw_sha256=raw_sha, network="none")
    if raw_sha != source["response_sha256"]:
        trace("stop", reason_code="SHA_MISMATCH", expected=source["response_sha256"], found=raw_sha)
        print("STOP SHA_MISMATCH: data/day1 does not match SOURCE.json")
        return 1

    try:
        watcher_a.require_filter_md()
        trace("check", check="filter_md_sha256", result="pass", sha256=watcher_a.FILTER_MD_SHA256)
        watcher_b.require_rubric()
        trace("check", check="rubric_version", result="pass", version=watcher_b.RUBRIC_VERSION)
    except (watcher_a.FilterShaMismatch, watcher_b.RubricMismatch) as e:
        code = str(e).split(":")[0]
        trace("stop", reason_code=code, detail=str(e))
        print(f"STOP {e}")
        return 1

    postings, report = load_postings(DAY1, keep_missing_title=True)
    trace("load", postings=report.loaded, skipped_no_title=report.skipped_no_title,
          duplicates_dropped=report.duplicates_dropped)

    a_rows = [watcher_a.evaluate(p) for p in postings]
    with open(OUT["filter_A"], "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=watcher_a.COLUMNS)
        w.writeheader()
        w.writerows(a_rows)
    a_counts = Counter(r["decision"] for r in a_rows)
    trace("watcher_a", rows=len(a_rows), **{k: a_counts.get(k, 0) for k in ("KEPT", "REJECTED", "CANNOT_TELL")})

    b_rows = [watcher_b.evaluate(p).row(p.id) for p in postings]
    with open(OUT["rubric_B"], "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=RUBRIC_COLUMNS)
        w.writeheader()
        w.writerows(b_rows)
    b_counts = Counter(r["decision"] for r in b_rows)
    trace("watcher_b", rows=len(b_rows), **{k: b_counts.get(k, 0) for k in ("keep", "reject", "cannot_tell")})

    kept = {r["id"] for r in a_rows if r["decision"] == "KEPT"} | {r["id"] for r in b_rows if r["decision"] == "keep"}
    check_rows = []
    for p in postings:
        if p.id not in kept:
            continue
        for name, fn in (("location", checks.location_check), ("sponsorship", checks.sponsorship_check),
                         ("pay", checks.pay_check)):
            out = fn(p)
            evidence = {k: v for k, v in out.items() if k not in ("result", "spans")}
            check_rows.append({"id": p.id, "check": name, "result": out["result"], "reason_code": None,
                               "spans": out["spans"], "evidence": evidence,
                               "source_file": rel(raw_path), "source_sha256": raw_sha})
    span_rows = []
    for row in check_rows:
        for i, span in enumerate(row["spans"]):
            sc = checks.span_check(span, row["id"], ROOT / row["source_file"], row["source_sha256"])
            span_rows.append({"id": row["id"], "check": "span_check", "result": sc["result"], "reason_code": None,
                              "of_check": row["check"], "span_index": i, "span": span, "detail": sc["detail"],
                              "source_file": row["source_file"], "source_sha256": row["source_sha256"]})
    all_rows = check_rows + span_rows
    with open(OUT["checks"], "w", encoding="utf-8") as f:
        for r in all_rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    c_counts = Counter((r["check"], r["result"].replace(" ", "_")) for r in all_rows)
    trace("checks", postings=len(kept), rows=len(all_rows),
          counts={f"{c}.{r}": n for (c, r), n in sorted(c_counts.items())})
    trace("end", result="ok")

    numbers = [("postings.total", report.loaded),
               ("watcher_a.rows", len(a_rows))]
    numbers += [(f"watcher_a.{d}", a_counts.get(d, 0)) for d in checks.KNOWN_RESULTS["watcher_a"]]
    numbers += [("watcher_b.rows", len(b_rows))]
    numbers += [(f"watcher_b.{d}", b_counts.get(d, 0)) for d in checks.KNOWN_RESULTS["watcher_b"]]
    numbers += [("kept_by_a_or_b", len(kept)), ("checks.rows", len(all_rows))]
    for check in ("location", "sponsorship", "pay", "span_check"):
        numbers.append((f"checks.{check}.postings", len({r["id"] for r in all_rows if r["check"] == check})))
        numbers += [(f"checks.{check}.{res}", c_counts.get((check, res), 0)) for res in checks.KNOWN_RESULTS[check]]
    numbers += [("trace.events", trace_n), ("trace.stops", 0)]

    lines = [
        "# Summary: offline day-one checks (Watchers A and B, content checks, span check)",
        "",
        "Written by scripts/run_day1_checks.py from its own counters. scripts/summary_recount.py",
        "recomputes every number below from the files under Sources. No network was used.",
        "Watcher A runs filter_v3 (PLAN amendment A1). Watcher B runs rubric_B.md version one.",
        "The content checks ran only on postings kept by A or B (O15).",
        "",
        "## Sources",
        "",
        f"- raw: {rel(raw_path)}",
        f"- filter_A: {rel(OUT['filter_A'])}",
        f"- rubric_B: {rel(OUT['rubric_B'])}",
        f"- checks: {rel(OUT['checks'])}",
        f"- trace: {rel(OUT['trace'])}",
        "- diff: none (no day-two fetch yet)",
        f"- provenance: {source['run_id']} (JS2 ledger {source['ledger_timestamp']}), "
        f"sha256 {raw_sha}, label seeded_js2_raw",
        f"- run: {run_id}",
        "",
        "## Numbers",
        "",
    ] + [f"- `{k}`: {v}" for k, v in numbers]
    OUT["summary"].write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"run {run_id}: offline, raw {rel(raw_path)} sha256 {raw_sha}")
    for k, v in numbers:
        print(f"{k:34} {v}")
    print("wrote " + ", ".join(rel(p) for p in OUT.values()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
