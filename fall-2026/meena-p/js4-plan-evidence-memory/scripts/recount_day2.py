"""Independent recount (PLAN step 9; E15, E20). Standard library only: imports nothing from
src/, re-reads the raw bodies and the memory snapshots itself, and re-derives every count.

Usage: .venv/bin/python -I scripts/recount_day2.py runs/<run_id>
Writes runs/<run_id>/recount.txt; exit 0 when every comparison holds, 1 otherwise.
"""

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _ids(body: bytes) -> set:
    data = json.loads(body)
    if data["meta"]["total"] != len(data["jobs"]):
        raise ValueError(f"meta.total {data['meta']['total']} != len(jobs) {len(data['jobs'])}")
    return {str(j["id"]) for j in data["jobs"]}


def _status(listing: str, url: str) -> str:
    # The rule of REVIEW follow-up 3, written out again here on purpose (not imported).
    if (listing == "unlisted" and url == "open") or (listing == "listed" and url == "closed"):
        return "disputed"
    return "gone" if listing == "unlisted" else "live"


def recount(run_dir: Path, root: Path = ROOT) -> tuple[bool, list[str]]:
    run_dir = Path(run_dir)
    lines, ok = [], True

    def check(name, claimed, recomputed):
        nonlocal ok
        same = claimed == recomputed
        ok &= same
        show = lambda v: len(v) if isinstance(v, (set, list)) else v  # noqa: E731
        lines.append(f"{'ok  ' if same else 'FAIL'} {name}: claimed {show(claimed)}, recomputed {show(recomputed)}")

    source = json.loads((root / "data" / "day1" / "SOURCE.json").read_text())
    d1_body = (root / "data" / "day1" / source["body_file"]).read_bytes()
    check("day-1 body sha256 == SOURCE.json", source["response_sha256"], hashlib.sha256(d1_body).hexdigest())
    fetches = [json.loads(x) for x in (run_dir / "fetch.jsonl").read_text().splitlines() if x]
    used = [f for f in fetches if f.get("used")]
    check("exactly one listing response used", 1, len(used))
    d2_path = run_dir / "raw" / used[0]["file"].split("/")[-1]
    d2_body = d2_path.read_bytes()
    check("day-2 body sha256 == fetch.jsonl", used[0]["sha256"], hashlib.sha256(d2_body).hexdigest())
    check("day-2 body bytes == fetch.jsonl", used[0]["bytes"], len(d2_body))
    d1, d2 = _ids(d1_body), _ids(d2_body)
    lines.append(f"     day-1 jobs {len(d1)}, day-2 jobs {len(d2)} (meta.total == len(jobs) on both)")

    diff = json.loads((run_dir / "diff.json").read_text())
    check("diff.new", set(diff["new"]), d2 - d1)
    check("diff.gone", set(diff["gone"]), d1 - d2)
    check("diff.unchanged", set(diff["unchanged"]), d1 & d2)
    check("E15 len(new)+len(unchanged) == day-2 count", len(diff["new"]) + len(diff["unchanged"]), len(d2))
    check("E15 len(gone)+len(unchanged) == day-1 count", len(diff["gone"]) + len(diff["unchanged"]), len(d1))

    v1 = json.loads((root / "memory" / "versions" / "v1.json").read_text())
    v2 = json.loads((root / "memory" / "versions" / "v2.json").read_text())
    check("memory v1 ids == day-1 ids", set(v1["state"]["postings"]), d1)
    check("memory v2 ids == day-1 ids | day-2 ids (O24 union)", set(v2["state"]["postings"]), d1 | d2)
    listed = {i for i, p in v2["state"]["postings"].items() if p["listing_status"]["value"] == "listed"}
    check("memory v2 listed ids == day-2 ids", listed, d2)
    wrong = [i for i, p in v2["state"]["postings"].items()
             if p["status"]["value"] != _status(p["listing_status"]["value"], p["url_status"]["value"])]
    check("memory v2 derived status == rule(listing_status, url_status), mismatches", 0, len(wrong))
    statuses = {}
    for p in v2["state"]["postings"].values():
        statuses[p["status"]["value"]] = statuses.get(p["status"]["value"], 0) + 1
    lines.append(f"     memory v2 derived status counts: {dict(sorted(statuses.items()))}")
    url_rows = [json.loads(x) for x in (run_dir / "checks.jsonl").read_text().splitlines()
                if '"liveness_url"' in x]
    url_rows = [r for r in url_rows if r["check"] == "liveness_url"]
    check("liveness_url rows <= 9 (O32)", True, len(url_rows) <= 9)
    for r in url_rows:
        stored = v2["state"]["postings"][r["id"]]["url_status"]["value"]
        check(f"url_status of sampled id {r['id']} in memory v2 == checks.jsonl", r["result"], stored)
    lines.append(f"RECOUNT: {'PASS' if ok else 'FAIL'}")
    return ok, lines


if __name__ == "__main__":
    run_dir = Path(sys.argv[1])
    passed, out = recount(run_dir)
    (run_dir / "recount.txt").write_text("\n".join(out) + "\n")
    print("\n".join(out))
    sys.exit(0 if passed else 1)
