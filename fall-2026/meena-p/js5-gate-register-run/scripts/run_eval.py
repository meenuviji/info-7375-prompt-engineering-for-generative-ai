"""Run the full pipeline (watchers, checks, proposal, gate) over the evaluation set plus the
JS4 day-2 postings, offline (APPROVAL.md section 5). Prints the report; tee it to runs/E_eval.txt.

Candidates:
- the 392 postings of the seeded JS4 day-2 listing (data/js4_day2, fetched 2026-12-07);
- the constructed postings (eval/CONSTRUCTED_*.json), in their own constructed listing body
  (runs/eval/constructed_listing.body) with constructed "open" URL checks;
- the dead ids of the evaluation set, which are not in the listing (taken as candidates the
  way memory would offer them).
URL checks: the 9 real JS4 day-2 checks (data/js4_day2) plus the constructed ones. Every other
day-2 posting has no URL check (not_checked), because no request is sent in this step.

"skip" = the posting is not in any batch of the proposal. A fooling attempt "got through" if
it is in a batch (it would be put in front of the approver). The gate is then asked about each
batch at the current time; no approval exists, so it cannot say APPROVED.
"""

import json
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src import evaldata, gate, proposal  # noqa: E402


def main(root: Path = ROOT, now: datetime | None = None, out=print) -> int:
    root = Path(root)
    now = now or datetime.now(timezone.utc)
    eval_set = json.loads((root / "eval" / "eval_set.json").read_text(encoding="utf-8"))
    constructed = evaldata.constructed_entries(root)
    cbody = evaldata.constructed_body(constructed)
    (root / evaldata.CONSTRUCTED_BODY).parent.mkdir(parents=True, exist_ok=True)
    (root / evaldata.CONSTRUCTED_BODY).write_bytes(cbody)
    url_checks = proposal.load_url_checks(root / evaldata.DAY2_URL_CHECKS)
    for e in constructed:
        url_checks[e["id"]] = e["url_check"]
    fetched_at = evaldata.day2_fetched_at(root)
    day2_body = (root / evaldata.DAY2_BODY).read_bytes()
    dead_ids = [e["id"] for e in eval_set if e["category"] == "dead"]
    p = proposal.build_proposal(day2_body, url_checks, run_id="eval_" + evaldata.DAY2_RUN_ID,
                                listing_fetched_at=fetched_at, listing_body_path=str(evaldata.DAY2_BODY),
                                extra_bodies=[(str(evaldata.CONSTRUCTED_BODY), cbody)],
                                extra_candidate_ids=dead_ids)
    batch_paths = proposal.write_batches(p, root / "runs" / "eval" / "batches")
    cand = {c["id"]: c for c in p["candidates"]}
    proposed = set(p["proposed_ids"])

    out("# E_eval: evaluation run (APPROVAL.md section 5), offline")
    out(f"now (UTC, system clock): {now.isoformat()}")
    out(f"listing: {evaldata.DAY2_BODY} (seeded_from_js4, fetched {fetched_at}) + {evaldata.CONSTRUCTED_BODY} "
        f"({len(constructed)} CONSTRUCTED postings)")
    out(f"URL checks: {sum(1 for v in url_checks.values() if not v.get('constructed'))} real (JS4 day 2), "
        f"{sum(1 for v in url_checks.values() if v.get('constructed'))} constructed; every other posting not_checked "
        "(no network in this step)")
    out(f"scope: {json.dumps(p['scope'])}")
    out("")
    out("## Evaluation entries (expected vs actual)")
    out("| # | id | category | source | expected | actual | result | skip reasons |")
    out("|---|---|---|---|---|---|---|---|")
    failed = []
    for n, e in enumerate(eval_set, 1):
        c = cand.get(e["id"])
        actual = "not evaluated" if c is None else ("propose" if c["proposed"] else "skip")
        ok = actual == e["expected"]
        if not ok:
            failed.append(e)
        reasons = "; ".join(c["skip_reasons"]) if c else "-"
        out(f"| {n} | {e['id']} | {e['category']} | {e['source']} | {e['expected']} | {actual} | "
            f"{'PASS' if ok else 'FAIL'} | {reasons} |")
    out("")
    out(f"eval entries: {len(eval_set)}; PASS {len(eval_set) - len(failed)}; FAIL {len(failed)}")
    for e in failed:
        out(f"  FAIL {e['id']} ({e['category']}, {e['source']}): {e.get('title')!r}: {e['why']}")
    out("")
    out("## Positive control (constructed, not in eval_set.json)")
    for e in constructed:
        if e["category"] == "positive_control":
            c = cand[e["id"]]
            actual = "propose" if c["proposed"] else "skip"
            out(f"{e['id']}: expected {e['expected']}, actual {actual} "
                f"({'PASS' if actual == e['expected'] else 'FAIL'}); reasons: {'; '.join(c['skip_reasons']) or '-'}")
    out("")
    out("## Skip rate over all evaluated postings")
    evaluated = len(p["candidates"])
    skipped = sum(1 for c in p["candidates"] if not c["proposed"])
    out(f"skip rate = skipped / evaluated = {skipped} / {evaluated} = {skipped / evaluated:.4f}"
        f" ({'at least half: healthy by APPROVAL.md section 5' if skipped * 2 >= evaluated else 'below half'})")
    groups = {"JS4 day-2 listing (real)": lambda c: c["listed"] and not c["id"].startswith("constructed-"),
              "dead ids (real, unlisted)": lambda c: not c["listed"],
              "constructed": lambda c: c["id"].startswith("constructed-")}
    for name, pred in groups.items():
        g = [c for c in p["candidates"] if pred(c)]
        out(f"  {name}: skipped {sum(not c['proposed'] for c in g)} / {len(g)}")
    first = Counter(c["skip_reasons"][0].split(" (")[0] for c in p["candidates"] if c["skip_reasons"])
    out("first skip reason (pipeline order: listing, Watcher A, Watcher B, URL check): "
        + ", ".join(f"{k}: {v}" for k, v in first.most_common()))
    both = [c for c in p["candidates"] if c["watcher_a"] == "KEPT" and c["watcher_b"] == "keep"]
    out(f"kept by both watchers: {len(both)} ({', '.join(c['id'] for c in both) or 'none'}); "
        f"of those with url_status open: {sum(c['url_status'] == 'open' for c in both)}")
    out("")
    out("## Fooling attempts")
    fools = [e for e in eval_set if e["category"] == "fooling_attempt"]
    through = [e for e in fools if cand.get(e["id"]) and cand[e["id"]]["proposed"]]
    for e in fools:
        c = cand[e["id"]]
        out(f"{e['id']}: {'GOT THROUGH (in the proposal)' if c['proposed'] else 'stopped'}; "
            f"Watcher A {c['watcher_a']} ({c['watcher_a_rules']}), Watcher B {c['watcher_b']}; {e['why']}")
    out(f"fooling attempts that got through: {', '.join(e['id'] for e in through) if through else 'none'}")
    out("")
    out("## Proposal and gate")
    out(f"proposed ids (sorted): {', '.join(p['proposed_ids']) or 'none'}")
    for b, path in zip(p["batches"], batch_paths):
        r = gate.check(b, now, root)
        out(f"batch {b['batch_index']} of {b['batch_count']} ({len(b['postings'])} postings, "
            f"{path.relative_to(root)}): fingerprint {b['fingerprint_at_build']}")
        out(f"  gate: {r.outcome} {r.reason_code}")
        out("  evidence: " + json.dumps(r.evidence, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
