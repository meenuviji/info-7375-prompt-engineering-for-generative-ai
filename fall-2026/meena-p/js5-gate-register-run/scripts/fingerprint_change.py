"""CONSTRUCTED approval and fingerprint-change demonstration (prompts/04_live_tools.md, BUILD 2). Offline.

Every input here is CONSTRUCTED: the posting is constructed-control-1 (eval/CONSTRUCTED_control.json,
the positive control), its URL check is a CONSTRUCTED "open" result (no request is sent).

  --build  refuse if runs/G_fingerprint_change_CONSTRUCTED/ exists. One-posting CONSTRUCTED listing,
           listing_fetched_at = now minus 1 minute, through both watchers and src/proposal.py; writes
           CONSTRUCTED_listing.body and batch_1.json there; prints the bound fields, the fingerprint and
           the scripts/approve.py command for Meena to type. Approves nothing.
  (Meena)  .venv/bin/python scripts/approve.py --approver "<name>" --batch-file <batch_1.json> --fingerprint <fp>
  --check  refuse if runs/G_fingerprint_change_CONSTRUCTED.txt exists. (1) gate batch_1.json with the
           recorded approval (expected APPROVED); (2) write changed_batch_1.json = the same batch with
           location changed to "London, United Kingdom", fingerprint recomputed as src/proposal.py does;
           gate it with the same approval (expected REFUSED FINGERPRINT_MISMATCH). Writes
           runs/G_fingerprint_change_CONSTRUCTED.txt. If (1) is not APPROVED, the actual verdict is
           recorded and nothing is retried.
The approval expires 24 h after the CONSTRUCTED listing time (APPROVAL.md section 1), so --check must
run within 24 h of --build. Every file: temp file + os.replace, never over an existing file.
"""

import argparse
import copy
import json
import shlex
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src import evaldata, gate, proposal  # noqa: E402
from src.fingerprint import BOUND_FIELDS, batch_fingerprint  # noqa: E402

DIR = Path("runs/G_fingerprint_change_CONSTRUCTED")
BODY = DIR / "CONSTRUCTED_listing.body"
BATCH = DIR / "batch_1.json"
CHANGED = DIR / "changed_batch_1.json"
OUT_TXT = Path("runs/G_fingerprint_change_CONSTRUCTED.txt")
POSTING_ID = "constructed-control-1"
RUN_ID = "CONSTRUCTED_fingerprint_change"
FIELD, NEW_VALUE = "location", "London, United Kingdom"


def approve_command(batch_rel: Path, fp: str) -> str:
    return (".venv/bin/python scripts/approve.py --approver " + shlex.quote(gate.APPROVER)
            + f" --batch-file {batch_rel} --fingerprint {fp}")


def build(root: Path, now: datetime, out) -> int:
    if (root / DIR).exists():
        out(f"REFUSED: {DIR} exists; nothing written.")
        return 1
    entry = next(e for e in evaldata.constructed_entries(root) if e["id"] == POSTING_ID)
    body = evaldata.constructed_body([entry])
    fetched = now - timedelta(minutes=1)
    url = {POSTING_ID: {**entry["url_check"], "request_time": (now - timedelta(seconds=30)).isoformat(),
                        "detail": "CONSTRUCTED URL check: no request was sent; set to open"}}
    p = proposal.build_proposal(body, url, run_id=RUN_ID, listing_fetched_at=fetched.isoformat(),
                                listing_body_path=str(BODY))
    c = p["candidates"][0]
    if p["proposed_ids"] != [POSTING_ID]:
        out(f"STOP: CONSTRUCTED {POSTING_ID} was not proposed ({c['skip_reasons']}); nothing written.")
        return 1
    proposal.atomic_write(root / BODY, body)
    proposal.write_batches(p, root / DIR)
    b = p["batches"][0]
    fp = batch_fingerprint(b)
    out(f"CONSTRUCTED fingerprint-change demo, --build at {now.isoformat()}")
    out(f"CONSTRUCTED listing: {BODY} (listing_fetched_at {fetched.isoformat()}); batch: {BATCH}")
    out(f"CONSTRUCTED posting through the real pipeline: Watcher A {c['watcher_a']} ({c['watcher_a_rules']}), "
        f"Watcher B {c['watcher_b']}, url_status {c['url_status']} (CONSTRUCTED, no request sent)")
    out("CONSTRUCTED bound fields:")
    for f in BOUND_FIELDS:
        out(f"  {f}: {b['postings'][0][f]!r}")
    out(f"scope: {json.dumps(b['scope'])}; batch {b['batch_index']} of {b['batch_count']}")
    out(f"fingerprint: {fp}")
    out(f"approval expires: {gate.expires_at(b['scope']).isoformat()} (run --check before then)")
    out("")
    out("To approve this CONSTRUCTED batch, Meena types (Claude Code does not run it):")
    out("  " + approve_command(BATCH, fp))
    return 0


def check(root: Path, now: datetime, out) -> int:
    if (root / OUT_TXT).exists():
        out(f"REFUSED: {OUT_TXT} exists; nothing written.")
        return 1
    if not (root / BATCH).exists():
        out(f"REFUSED: {BATCH} does not exist; run --build first.")
        return 1
    if (root / CHANGED).exists():
        out(f"REFUSED: {CHANGED} exists; nothing written.")
        return 1
    batch = json.loads((root / BATCH).read_text(encoding="utf-8"))
    fp = batch_fingerprint(batch)
    records, _ = gate.read_approvals(root)
    used = [r for r in records if r["fingerprint"] == fp]
    r1 = gate.check(batch, now, root)

    changed = copy.deepcopy(batch)
    old_value = changed["postings"][0][FIELD]
    changed["postings"][0][FIELD] = NEW_VALUE
    changed["fingerprint_at_build"] = batch_fingerprint(changed)      # as src/proposal.py sets it
    proposal.atomic_write(root / CHANGED, (json.dumps(changed, indent=2, ensure_ascii=False, sort_keys=True)
                                           + "\n").encode("utf-8"))
    fp2 = changed["fingerprint_at_build"]
    r2 = gate.check(changed, now, root)

    lines = [
        "# G_fingerprint_change_CONSTRUCTED: CONSTRUCTED input (constructed-control-1), not a real posting",
        f"prompts/04_live_tools.md BUILD 2; --check at {now.isoformat()}",
        f"CONSTRUCTED batch: {BATCH}; CONSTRUCTED changed batch: {CHANGED}; listing {BODY}",
        "",
        f"approval record(s) used (runs/approvals.jsonl, fingerprint {fp}): {len(used)}",
        *[f"  {json.dumps(r, sort_keys=True, ensure_ascii=False)}" for r in used],
        "",
        f"(1) CONSTRUCTED batch_1.json, fingerprint {fp}",
        f"    verdict: {r1.outcome} {r1.reason_code} (expected APPROVED)",
        "    evidence: " + json.dumps(r1.evidence, sort_keys=True, ensure_ascii=False),
    ]
    if r1.outcome != gate.APPROVED:
        lines.append(f"    NOT APPROVED: the actual verdict is recorded above ({r1.outcome} {r1.reason_code}); "
                     "not retried.")
    lines += [
        "",
        f"(2) CONSTRUCTED changed_batch_1.json: one bound field changed, {FIELD}: {old_value!r} -> {NEW_VALUE!r}",
        f"    fingerprint {fp2} (recomputed; was {fp}; differs: {fp2 != fp})",
        f"    verdict with the SAME approval: {r2.outcome} {r2.reason_code} (expected REFUSED FINGERPRINT_MISMATCH)",
        "    evidence: " + json.dumps(r2.evidence, sort_keys=True, ensure_ascii=False),
    ]
    if (r2.outcome, r2.reason_code) != (gate.REFUSED, "FINGERPRINT_MISMATCH"):
        lines.append(f"    NOT AS EXPECTED: {r2.outcome} {r2.reason_code}; not retried.")
    proposal.atomic_write(root / OUT_TXT, ("\n".join(lines) + "\n").encode("utf-8"))
    for line in lines:
        out(line)
    return 0


def main(argv=None, root: Path = ROOT, now: datetime | None = None, out=print) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--build", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = ap.parse_args(argv)
    now = now or datetime.now(timezone.utc)
    return build(Path(root), now, out) if args.build else check(Path(root), now, out)


if __name__ == "__main__":
    sys.exit(main())
