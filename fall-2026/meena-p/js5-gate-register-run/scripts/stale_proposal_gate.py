"""Build the proposal from the seeded JS4 day-2 data as it is (fetched 2026-12-07) and ask the
gate about every batch at the current time. Offline. Tee to runs/A_stale_proposal_gate.txt.

APPROVAL.md predicts DEFERRED (the data are more than 24 hours old).
URL checks: only the 9 real JS4 day-2 checks exist; no request is sent in this step.
Batch files go to runs/proposals/<run_id>/ unless --batch-dir names another (new) folder;
an existing batch file is never overwritten (prompts/03_fixes.md).
"""

import argparse
import json
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src import evaldata, gate, proposal  # noqa: E402


def main(root: Path = ROOT, now: datetime | None = None, out=print, batch_dir: str | None = None) -> int:
    root = Path(root)
    now = now or datetime.now(timezone.utc)
    fetched_at = evaldata.day2_fetched_at(root)
    url_checks = proposal.load_url_checks(root / evaldata.DAY2_URL_CHECKS)
    p = proposal.build_proposal((root / evaldata.DAY2_BODY).read_bytes(), url_checks, run_id=evaldata.DAY2_RUN_ID,
                                listing_fetched_at=fetched_at, listing_body_path=str(evaldata.DAY2_BODY))
    paths = proposal.write_batches(p, root / (batch_dir or Path("runs") / "proposals" / evaldata.DAY2_RUN_ID))
    c = p["candidates"]
    out("# A_stale_proposal_gate: gate on a proposal from the JS4 day-2 data as it is (offline)")
    out(f"now (UTC, system clock): {now.isoformat()}")
    out(f"listing: {evaldata.DAY2_BODY} (seeded_from_js4), fetched {fetched_at}")
    out(f"scope: {json.dumps(p['scope'])}")
    out(f"candidates: {len(c)}; Watcher A {dict(Counter(x['watcher_a'] for x in c))}; "
        f"Watcher B {dict(Counter(x['watcher_b'] for x in c))}")
    both = [x for x in c if x["watcher_a"] == "KEPT" and x["watcher_b"] == "keep"]
    out(f"kept by both watchers: {len(both)}; url_status over all candidates: "
        f"{dict(Counter(x['url_status'] for x in c))}")
    out(f"proposed: {len(p['proposed_ids'])} ({', '.join(p['proposed_ids']) or 'none'}); "
        f"batches: {len(p['batches'])}")
    for b, path in zip(p["batches"], paths):
        r = gate.check(b, now, root)
        out(f"batch {b['batch_index']} of {b['batch_count']} ({len(b['postings'])} postings, "
            f"{path.relative_to(root)}): fingerprint {b['fingerprint_at_build']}")
        out(f"GATE: {r.outcome} {r.reason_code}")
        out("evidence: " + json.dumps(r.evidence, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--batch-dir", help="folder for batch files, relative to the JS5 folder")
    sys.exit(main(batch_dir=ap.parse_args().batch_dir))
