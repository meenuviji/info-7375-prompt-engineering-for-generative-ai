"""Claim-to-evidence check for the JS5 final report (prompts/05_docs.md). Offline.

Reads claims/claims.json: {"claims": [{id, claim, evidence: [{file, must_contain}], status_expected}],
"removed": [{id, claim, origin, reason}]}. A claim is SUPPORTED only if it has at least one evidence
item and every evidence file
  - exists inside this folder and is not empty (or whitespace-only),
  - is tracked by git (git ls-files), and
  - contains its must_contain string exactly.
Otherwise it is UNSUPPORTED, with each reason listed. Removed claims are listed with their reason.
Exit 1 if a claim expected SUPPORTED is UNSUPPORTED (or a claim expected UNSUPPORTED is SUPPORTED).

  .venv/bin/python scripts/check_claims.py                 # print only; writes nothing
  .venv/bin/python scripts/check_claims.py --write         # also write runs/C_claims_check_06.txt (new file)
  .venv/bin/python scripts/check_claims.py --claims-md     # also write CLAIMS.md from claims.json and the
                                                           # statuses in runs/C_claims_check_06.txt
                                                           # (CLAIMS.md is generated, so it is replaced)
  .venv/bin/python scripts/check_claims.py --packet-links  # also check every link in packet/*.md with
                                                           # audit_submission.py's link checker and write
                                                           # runs/C_packet_links.txt (new file)
Files are written as a temp file in the same folder, then os.replace; an existing runs/ file is never replaced.
runs/C_claims_check.txt (prompts/05_docs.md) is the earlier record, kept unchanged; prompts/06_claims_fixes.md
moved OUT to runs/C_claims_check_06.txt, which supersedes it.
"""

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLAIMS = Path("claims/claims.json")
OUT = Path("runs/C_claims_check_06.txt")
EARLIER = Path("runs/C_claims_check.txt")
CLAIMS_MD = Path("CLAIMS.md")
PACKET_LINKS = Path("runs/C_packet_links.txt")
STATUS_LINE = re.compile(r"^(?P<id>[A-Z]+\d+) (?P<status>SUPPORTED|UNSUPPORTED) ")


def write_new(path: Path, text: str, replace: bool = False) -> None:
    if path.exists() and not replace:
        raise FileExistsError(f"{path} exists; not replaced")
    tmp = path.with_name(f".{path.name}.tmp-{os.getpid()}")
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(tmp, path)


def git_tracked(root: Path) -> set[str]:
    out = subprocess.run(["git", "-c", "core.quotepath=false", "ls-files", "-z"], cwd=root, check=True,
                         capture_output=True).stdout.decode("utf-8")
    return {p for p in out.split("\0") if p}


def check_evidence(root: Path, item: dict, tracked: set[str]) -> list[str]:
    rel = item["file"]
    p = (root / rel).resolve()
    if not p.is_relative_to(root.resolve()):
        return [f"{rel}: outside the folder"]
    if not p.is_file():
        return [f"{rel}: missing"]
    text = p.read_text(encoding="utf-8", errors="replace")
    problems = []
    if not text.strip():
        problems.append(f"{rel}: empty")
    if rel not in tracked:
        problems.append(f"{rel}: not tracked by git")
    if item["must_contain"] not in text:
        problems.append(f"{rel}: does not contain {item['must_contain']!r}")
    return problems


def evaluate(root: Path, data: dict, tracked: set[str]) -> list[dict]:
    results = []
    for c in data["claims"]:
        problems = [] if c["evidence"] else ["no evidence record"]
        for item in c["evidence"]:
            problems += check_evidence(root, item, tracked)
        status = "UNSUPPORTED" if problems else "SUPPORTED"
        results.append({"id": c["id"], "status": status, "expected": c["status_expected"], "problems": problems})
    return results


def report(data: dict, results: list[dict]) -> tuple[list[str], int]:
    lines = ["# C_claims_check: claims/claims.json checked by scripts/check_claims.py (prompts/06_claims_fixes.md)", ""]
    bad = 0
    for c, r in zip(data["claims"], results):
        ok = r["status"] == r["expected"]
        bad += not ok
        lines.append(f"{r['id']} {r['status']} (expected {r['expected']}{'' if ok else ', MISMATCH'}): {c['claim']}")
        for item in c["evidence"]:
            lines.append(f"    evidence {item['file']}: {item['must_contain']!r}")
        for p in r["problems"]:
            lines.append(f"    problem: {p}")
        if c.get("why_unsupported"):
            lines.append(f"    why unsupported: {c['why_unsupported']}")
    lines += ["", "## Removed claims (not made)"]
    for o in data.get("removed", []):
        lines.append(f"{o['id']} REMOVED: {o['claim']}")
        lines.append(f"    origin: {o['origin']}")
        lines.append(f"    reason: {o['reason']}")
    sup = sum(r["status"] == "SUPPORTED" for r in results)
    lines += ["", f"summary: {sup} SUPPORTED, {len(results) - sup} UNSUPPORTED, "
                  f"{len(data.get('removed', []))} removed; {bad} differ from status_expected"]
    return lines, (1 if bad else 0)


def claims_md(data: dict, check_text: str) -> str:
    status = {m["id"]: m["status"] for m in map(STATUS_LINE.match, check_text.splitlines()) if m}
    link = lambda f: f"[{f}]({f})"  # noqa: E731  (CLAIMS.md is at the folder root)
    rows = [c for c in data["claims"] if c["status_expected"] == "SUPPORTED"]
    unsup = [c for c in data["claims"] if c["status_expected"] != "SUPPORTED"]
    out = ["# CLAIMS", "",
           f"Generated from [claims/claims.json]({CLAIMS}) by `scripts/check_claims.py --claims-md` and checked "
           f"by [scripts/check_claims.py](scripts/check_claims.py). The status column is copied from "
           f"[{OUT}]({OUT}), which supersedes [{EARLIER}]({EARLIER}) (kept unchanged as the earlier "
           f"record). A claim is SUPPORTED only if every evidence file exists, is non-empty, is "
           "tracked by git and contains the exact string listed under it in claims/claims.json.", "",
           "SEEDED = copied from JS4 (data/js4_day2, fetched 2026-12-07). CONSTRUCTED = made up for a test, "
           "not a real posting. Live = fetched on 2026-12-14 UTC by scripts/live_run.py and "
           "scripts/controlled_failure.py.", "",
           "| id | claim | evidence | status |", "|---|---|---|---|"]
    for c in rows:
        files = list(dict.fromkeys(e["file"] for e in c["evidence"]))
        out.append(f"| {c['id']} | {c['claim']} | {'<br>'.join(link(f) for f in files)} | {status.get(c['id'], '?')} |")
    for c in rows:
        if c.get("note"):
            out += ["", f"{c['id']}: {c['note']}"]
    out += ["", "## Unsupported claims (kept visible, not made)", "",
            "| id | claim | why no record supports it | status |", "|---|---|---|---|"]
    for c in unsup:
        out.append(f"| {c['id']} | {c['claim']} | {c.get('why_unsupported', '')} | {status.get(c['id'], '?')} |")
    out += ["", "## Orphan claim removed", ""]
    for o in data.get("removed", []):
        out += [f"**{o['id']}**: \"{o['claim']}\"", "",
                f"- Origin: {o['origin']}", f"- Why removed: {o['reason']}",
                f"- Superseded by: {link(o['superseded_by'])}", ""]
    return "\n".join(out).rstrip() + "\n"


def packet_links(root: Path) -> list[str]:
    sys.path.insert(0, str(root))
    import audit_submission as au
    auditor = au.Auditor(root, "build")
    lines = ["# C_packet_links: every link in packet/*.md, checked with audit_submission.py's link checker "
             "(prompts/05_docs.md)", ""]
    n = bad = 0
    for doc in auditor.packet_docs():
        for lineno, written, target in au.link_targets((root / doc).read_text(encoding="utf-8")):
            problem = auditor.link_problem(doc, target)
            n += 1
            bad += bool(problem)
            lines.append(f"{'FAIL' if problem else 'OK  '} {doc}:{lineno} {target}"
                         + (f"  ({problem})" if problem else ""))
    lines += ["", f"summary: {n} link(s), {n - bad} OK, {bad} FAIL"]
    return lines


def main(argv=None, root: Path = ROOT, tracked=None, out=print) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--claims-md", action="store_true")
    ap.add_argument("--packet-links", action="store_true")
    args = ap.parse_args(argv)
    root = Path(root)
    data = json.loads((root / CLAIMS).read_text(encoding="utf-8"))
    results = evaluate(root, data, git_tracked(root) if tracked is None else tracked)
    lines, code = report(data, results)
    for line in lines:
        out(line)
    if args.write:
        write_new(root / OUT, "\n".join(lines) + "\n")
        out(f"wrote {OUT}")
    if args.claims_md:
        write_new(root / CLAIMS_MD, claims_md(data, (root / OUT).read_text(encoding="utf-8")), replace=True)
        out(f"wrote {CLAIMS_MD}")
    if args.packet_links:
        plines = packet_links(root)
        write_new(root / PACKET_LINKS, "\n".join(plines) + "\n")
        for line in plines:
            out(line)
        out(f"wrote {PACKET_LINKS}")
    return code


if __name__ == "__main__":
    sys.exit(main())
