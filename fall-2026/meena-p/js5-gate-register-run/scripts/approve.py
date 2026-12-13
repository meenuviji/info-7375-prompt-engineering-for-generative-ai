"""Record a person's approval of one batch: the only writer of runs/approvals.jsonl.

Usage:
  .venv/bin/python scripts/approve.py --approver "Meena Periasamy" \
      --batch-file runs/<...>/batch_1.json --fingerprint <sha256 shown in the batch you read>

It recomputes the batch's fingerprint (src/fingerprint.py) from the batch file and refuses,
writing nothing, if it differs from --fingerprint: you approve the batch you read, not a file
that changed since. It records whatever --approver says; whether that person may approve is
the gate's judgement (src/gate.py), so a wrong approver is recorded and then REFUSED.

Record: {approver, fingerprint, scope, approved_at, expires_at}
  expires_at = listing_fetched_at + 24 h (APPROVAL.md section 1). The other expiry condition,
  "a newer run exists", is checked by the gate when it is asked.

The agent never runs this script for a real approval (APPROVAL.md: the agent never approves
its own proposal). Tests call main() against a temporary folder.
"""

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src import gate  # noqa: E402
from src.fingerprint import SCOPE_FIELDS, FingerprintError, batch_fingerprint  # noqa: E402


def main(argv=None, root: Path = ROOT, now: datetime | None = None, out=print) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--approver", required=True)
    ap.add_argument("--batch-file", required=True)
    ap.add_argument("--fingerprint", required=True)
    args = ap.parse_args(argv)
    root = Path(root)
    batch_path = Path(args.batch_file)
    if not batch_path.is_absolute():
        batch_path = root / batch_path
    batch = json.loads(batch_path.read_text(encoding="utf-8"))
    try:
        fp = batch_fingerprint(batch)
    except FingerprintError as e:
        out(f"REFUSED to record: {e}")
        return 1
    if fp != args.fingerprint.strip().lower():
        out(f"REFUSED to record: --fingerprint {args.fingerprint} != fingerprint recomputed from "
            f"{args.batch_file}: {fp}. Nothing written.")
        return 1
    now = now or datetime.now(timezone.utc)
    scope = {k: batch["scope"][k] for k in SCOPE_FIELDS}
    record = {"approver": args.approver, "fingerprint": fp, "scope": scope,
              "approved_at": now.isoformat(), "expires_at": gate.expires_at(scope).isoformat()}
    path = root / gate.APPROVALS_FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, sort_keys=True, ensure_ascii=False) + "\n")
    out(f"recorded approval by {args.approver!r} of {args.batch_file} (fingerprint {fp}) in {gate.APPROVALS_FILE}; "
        f"expires {record['expires_at']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
