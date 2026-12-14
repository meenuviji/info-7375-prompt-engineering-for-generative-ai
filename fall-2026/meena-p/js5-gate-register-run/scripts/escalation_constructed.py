"""CONSTRUCTED escalation case: an observed ESCALATED verdict (prompts/03_fixes.md item 5). Offline.

One CONSTRUCTED posting that mentions a security clearance, in a CONSTRUCTED one-item listing
with current timestamps and a CONSTRUCTED "open" URL check (no request is sent). It goes
through the real pipeline (both watchers, src/proposal.py, src/gate.py). Writes (new files only):
- runs/H_escalation_CONSTRUCTED/CONSTRUCTED_listing.body
- runs/H_escalation_CONSTRUCTED/batch_1.json
- runs/H_escalation_CONSTRUCTED.txt
"""

import html
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src import gate, proposal  # noqa: E402

OUT_DIR = Path("runs/H_escalation_CONSTRUCTED")
OUT_TXT = Path("runs/H_escalation_CONSTRUCTED.txt")
BODY = OUT_DIR / "CONSTRUCTED_listing.body"
TEXT = ("<p>Write SQL and Python and build dashboards in Tableau for our public-sector team.</p>"
        "<p>The annual base salary range for this role is $85,000 - $105,000 USD.</p>"
        "<p>Applicants must hold an active U.S. security clearance or be able to obtain one.</p>")


def quote_line(path: str, needle: str) -> str:
    for n, line in enumerate((ROOT / path).read_text(encoding="utf-8").splitlines(), 1):
        if needle in line:
            return f"{path}:{n}: {line.strip()}"
    return f"{path}: (line containing {needle!r} not found)"


def main(root: Path = ROOT, now: datetime | None = None, out=print) -> int:
    root = Path(root)
    now = now or datetime.now(timezone.utc)
    fetched = now - timedelta(minutes=1)
    job = {"id": "constructed-clearance-1", "title": "Junior Data Analyst", "location": {"name": "Austin, Texas, USA"},
           "absolute_url": "https://example.invalid/constructed/constructed-clearance-1",
           "content": html.escape(TEXT), "constructed": True}
    body = json.dumps({"CONSTRUCTED": "one-item listing for prompts/03_fixes.md item 5; not fetched from any board",
                       "jobs": [job], "meta": {"total": 1}}, indent=2).encode("utf-8")
    proposal.atomic_write(root / BODY, body)
    url = {"constructed-clearance-1": {
        "result": "open", "final_status": 200, "final_url": job["absolute_url"],
        "request_time": (now - timedelta(seconds=30)).isoformat(), "constructed": True,
        "detail": "CONSTRUCTED URL check: no request was sent; set to open"}}
    p = proposal.build_proposal(body, url, run_id="CONSTRUCTED_escalation", listing_fetched_at=fetched.isoformat(),
                                listing_body_path=str(BODY))
    c = p["candidates"][0]
    batch = p["batches"][0]
    proposal.write_batches(p, root / OUT_DIR)
    r = gate.check(batch, now, root)
    row = next((x for x in (root / "runs/E_eval.txt").read_text(encoding="utf-8").splitlines()
                if "| constructed-auth-2 |" in x), "(row not found)")
    lines = [
        "# H_escalation_CONSTRUCTED: CONSTRUCTED input, not a real posting (prompts/03_fixes.md item 5)",
        f"gate time (UTC): {now.isoformat()}; CONSTRUCTED listing fetched_at {fetched.isoformat()} (1 minute "
        "before); CONSTRUCTED URL check: open, 30 s before, no request sent",
        f"listing: {BODY} sha256 {proposal.sha256(body)}; batch: {OUT_DIR}/batch_1.json",
        f"posting: {job['id']} | {job['title']} | {job['location']['name']}",
        f"Watcher A: {c['watcher_a']} ({c['watcher_a_rules']}); Watcher B: {c['watcher_b']}; "
        f"proposed: {c['proposed']} (the watchers do not look for clearances)",
        f"fingerprint: {gate.batch_fingerprint(batch)}",
        "",
        f"VERDICT: {r.outcome} {r.reason_code}",
        "quoted text (gate evidence): " + json.dumps(r.evidence.get("security_clearance"), ensure_ascii=False),
        "evidence: " + json.dumps(r.evidence, sort_keys=True, ensure_ascii=False),
        "",
        "## The SPONSORSHIP_WORDING branch in the real pipeline",
        "It cannot be reached by a proposal from src/proposal.py: a posting whose sponsorship wording is outside",
        "the O12 list gets sponsorship_check result 'Not checked'; Watcher B maps that to not_checked and then",
        "decides cannot_tell; the proposal keeps only Watcher B 'keep'. So such a posting never reaches a batch.",
        "  " + quote_line("src/checks.py", 'return {"result": "Not checked", "reason": "sponsorship wording outside'),
        "  " + quote_line("src/watcher_b.py", '"Not checked": "not_checked"}[sponsorship["result"]]'),
        "  " + quote_line("src/watcher_b.py", 'res.decision = "cannot_tell"'),
        "  " + quote_line("src/proposal.py", 'if b.decision != "keep":'),
        "Observed in the evaluation (runs/E_eval.txt, row constructed-auth-2):",
        "  " + row,
        "The branch is reachable only for a batch that bypasses the watchers, such as the SEEDED trigger of",
        "scripts/controlled_failure.py, which therefore passes over ids whose text would escalate.",
    ]
    proposal.atomic_write(root / OUT_TXT, ("\n".join(lines) + "\n").encode("utf-8"))
    for line in lines:
        out(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
