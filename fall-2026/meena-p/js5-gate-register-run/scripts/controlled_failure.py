"""Controlled-failure trigger that isolates the URL check (CONTROLLED_FAILURE.md; prompts/03_fixes.md item 3).

The prediction: a posting that has closed since JS4's Dec 6 memory rides into a proposal, and
the independent URL check (a fresh GET of the posting page on careers.datadoghq.com) must stop
the approval from counting. A proposal built from Dec 6 data alone is caught first by
STALE_DATA (runs/A_stale_proposal_gate.txt), so this trigger binds the proposal to TONIGHT's
listing fetch time: the data-age check passes, and only the URL check can catch a closed id.

Inputs:
- --listing: tonight's fresh Greenhouse listing body (a file inside this folder), with
  --listing-fetched-at (its request time, ISO with timezone) and --run-id;
- data/js4_day2/v2.json (JS4 memory v2, SEEDED from JS4) and the Dec 6 listing body it was built
  from (data/js4_day2/greenhouse_datadog_attempt1.body; its sha256 must equal v2's source_sha256).

Selection (at most MAX_IDS = 4 ids, the request budget): ids that memory v2 records as listed
on Dec 6, sorted by id (src/fingerprint.id_sort_key):
- gone: not in tonight's listing; the first 2. Their bound fields are the Dec 6 facts (from the
  Dec 6 listing body that memory v2 was built from);
- control: also in tonight's listing; the first 2. Their bound fields come from tonight's body.
An id whose text would make the gate ESCALATE (sponsorship wording outside O12, or a security
clearance) is passed over and recorded, so that escalation cannot pre-empt the URL check.

The trigger proposal is SEEDED: it does not pass through the watchers (Watcher A kept 0 of
392 on Dec 6, so a watcher-filtered proposal would be empty and test nothing). Its batch file
is runs/F_controlled_failure/SEEDED_trigger_batch.json, first field "label": "SEEDED_trigger".

URL checks: only with --live. Each picked id's absolute_url is fetched through
src/fetch_url.py (allow-list from config/run.json on every hop, redirects by hand, no retries)
behind src/policy.py's SecurityPolicy, at most MAX_IDS requests in all (redirect hops count).
src/fetch_url.py keeps only the final response body; for redirect hops it records the status,
Location and Date header in the chain. Every final body and every record is saved under
runs/F_controlled_failure/. src/checks.url_status classifies each as open / closed / not_checked.

Then: the gate on the trigger; recovery = the same proposal without the closed ids (a new
fingerprint) and the gate on it. Nothing is approved here: approval is Meena's, by hand, with
scripts/approve.py. Without --live nothing is fetched and nothing is written (dry run: the
selection and the trigger batch are printed, and the gate says URL_NOT_CHECKED).
The whole record goes to runs/F_controlled_failure.txt (never overwritten).
"""

import argparse
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src import checks, gate, proposal, runconfig  # noqa: E402
from src.fetch_url import BudgetExceeded, fetch_url  # noqa: E402
from src.fingerprint import batch_fingerprint, id_sort_key  # noqa: E402
from src.memory import greenhouse_ids  # noqa: E402
from src.policy import SecurityPolicy  # noqa: E402
from src.postings import LoadReport, parse_greenhouse, records_to_postings  # noqa: E402

MAX_IDS = 4            # request budget for this trigger (config/run.json arithmetic, src/COPIED_FROM.md)
PER_ROLE = 2           # up to 2 gone + up to 2 controls
MEMORY = "data/js4_day2/v2.json"
MEMORY_BODY = "data/js4_day2/greenhouse_datadog_attempt1.body"
OUT_DIR = Path("runs/F_controlled_failure")
OUT_TXT = Path("runs/F_controlled_failure.txt")
URL_REASONS = {"URL_CLOSED", "URL_NOT_CHECKED", "URL_CHECK_BEFORE_LISTING"}


class Refused(Exception):
    pass


def which_check(reason_code: str) -> str:
    if reason_code in URL_REASONS:
        return "URL check (fresh GET of the posting page)"
    if reason_code == "STALE_DATA":
        return "STALE_DATA (data age)"
    return f"other ({reason_code})"


class GuardedTransport:
    """src/policy.py is asked before every request; only then does the inner transport send."""

    def __init__(self, policy: SecurityPolicy, inner):
        self.policy, self.inner = policy, inner

    def get(self, url, timeout):
        self.policy.validate_network_request("GET", url)
        return self.inner.get(url, timeout)


class Budget:
    def __init__(self, max_requests: int, max_seconds: int, monotonic=time.monotonic):
        self.max_requests, self.max_seconds, self.monotonic = max_requests, max_seconds, monotonic
        self.start, self.used = monotonic(), 0

    def on_request(self, url: str) -> None:
        if self.used >= self.max_requests:
            raise BudgetExceeded(f"controlled-failure budget of {self.max_requests} requests reached")
        if self.monotonic() - self.start >= self.max_seconds:
            raise BudgetExceeded(f"max_wall_clock_seconds {self.max_seconds} reached")
        self.used += 1


def _postings(body: bytes, board: str) -> tuple[dict, dict]:
    data = json.loads(body)
    jobs = {str(j["id"]): j for j in data["jobs"]}
    posts = {p.id: p for p in records_to_postings(parse_greenhouse(board, data), LoadReport(), keep_missing_title=True)}
    return jobs, posts


def _escalates(posting) -> str | None:
    if checks.sponsorship_check(posting)["result"] == "Not checked":
        return "sponsorship wording outside O12 (the gate would ESCALATE first)"
    if gate.CLEARANCE.search(posting.description or ""):
        return "security clearance mentioned (the gate would ESCALATE first)"
    return None


def select(memory: dict, tonight_ids: set, dec6: tuple, tonight: tuple) -> tuple[list[dict], list[dict]]:
    """Returns (picked, passed_over). Each picked: {id, role, why, source}."""
    listed = [pid for pid, f in memory["postings"].items() if f["listing_status"]["value"] == "listed"]
    listed.sort(key=id_sort_key)
    picked, passed = [], []
    for role, pool, (jobs, posts), why in (
            ("gone", [i for i in listed if i not in tonight_ids], dec6,
             "memory v2 says listed on Dec 6; not in tonight's listing"),
            ("control", [i for i in listed if i in tonight_ids], tonight,
             "memory v2 says listed on Dec 6; also in tonight's listing")):
        n = 0
        for pid in pool:
            if n == PER_ROLE:
                break
            if pid not in posts:
                passed.append({"id": pid, "role": role, "why": "not in the listing body its facts would come from"})
                continue
            esc = _escalates(posts[pid])
            if esc:
                passed.append({"id": pid, "role": role, "why": esc})
                continue
            picked.append({"id": pid, "role": role,
                           "why": f"{why}; first {PER_ROLE} {role} ids by id order (passed over: see below)"})
            n += 1
    assert len(picked) <= MAX_IDS
    return picked, passed


def _seeded(batch: dict, label: str, note: str) -> dict:
    return {"label": label, "note": note, **batch}


def run(root: Path, listing: str, fetched_at: str, run_id: str, live: bool, transport=None, now=None,
        out=print, memory_path: str = MEMORY, memory_body_path: str = MEMORY_BODY) -> int:
    root = Path(root)
    cfg = runconfig.load(root / "config" / "run.json")
    fetched = gate.parse_time(fetched_at)
    started = now or datetime.now(timezone.utc)
    if started - fetched > gate.MAX_AGE:
        raise Refused(f"tonight's listing was fetched {fetched_at}, more than 24 h before {started.isoformat()}: "
                      "the trigger would be caught by STALE_DATA, not the URL check. Fetch a fresh listing first.")
    if live and ((root / OUT_DIR).exists() or (root / OUT_TXT).exists()):
        raise Refused(f"{OUT_DIR} or {OUT_TXT} already exists; a recorded run is never overwritten")

    listing_rel = str(Path(listing))
    tonight_body = (root / listing_rel).read_bytes()
    tonight_ids = set(greenhouse_ids(tonight_body))            # also checks meta.total == len(jobs)
    memory_doc = json.loads((root / memory_path).read_text(encoding="utf-8"))
    memory = memory_doc["state"]
    dec6_body = (root / memory_body_path).read_bytes()
    if proposal.sha256(dec6_body) != memory["source_sha256"]:
        raise Refused(f"{memory_body_path} sha256 {proposal.sha256(dec6_body)} != memory v2 source_sha256 "
                      f"{memory['source_sha256']}")
    dec6 = _postings(dec6_body, cfg.board)
    tonight = _postings(tonight_body, cfg.board)
    picked, passed = select(memory, tonight_ids, dec6, tonight)

    sha_tonight, sha_dec6 = proposal.sha256(tonight_body), proposal.sha256(dec6_body)
    bodies = {sha_tonight: listing_rel, sha_dec6: memory_body_path}
    bound = {}
    for p in picked:
        jobs, posts = dec6 if p["role"] == "gone" else tonight
        sha = sha_dec6 if p["role"] == "gone" else sha_tonight
        bound[p["id"]] = proposal._bound_posting(posts[p["id"]], jobs[p["id"]], sha)
        p["memory_v2"] = {k: memory["postings"][p["id"]][k]["value"] for k in ("listing_status", "url_status", "status",
                                                                                  "last_seen")}
    scope = {"board": cfg.board, "run_id": run_id, "fetch_date": fetched.date().isoformat(),
             "listing_fetched_at": fetched_at}

    # URL checks (live only)
    results, saved = {}, []
    if live:
        policy = SecurityPolicy(root)
        if transport is None:
            from src.fetch import RequestsTransport
            transport = RequestsTransport()
        net = GuardedTransport(policy, transport)
        budget = Budget(min(MAX_IDS, cfg.max_requests_per_board), cfg.max_wall_clock_seconds)
        for p in picked:
            pid = p["id"]
            f = fetch_url(bound[pid]["absolute_url"], cfg, transport=net, on_request=budget.on_request)
            rec = {"id": pid, "check": "liveness_url", **checks.url_status(f, checks.load_markers(
                root / "config" / "markers_v1.json"))}
            if f.body is not None:
                path = root / OUT_DIR / f"{pid}.body"
                proposal.atomic_write(path, f.body)
                rec["body_file"], rec["body_sha256"] = str(OUT_DIR / f"{pid}.body"), proposal.sha256(f.body)
                saved.append(rec["body_file"])
            proposal.atomic_write(root / OUT_DIR / f"{pid}.json",
                                  (json.dumps(rec, indent=2, sort_keys=True) + "\n").encode("utf-8"))
            saved.append(str(OUT_DIR / f"{pid}.json"))
            results[pid] = rec
    gate_now = datetime.now(timezone.utc) if now is None else now

    def batch_of(ids, label, note):
        ev = {i: {"url_check": proposal.url_evidence(results, i), "role": next(p["role"] for p in picked if p["id"] == i)}
              for i in ids}
        b = proposal.split_into_batches(scope, [bound[i] for i in ids], ev,
                                        {s: r for s, r in bodies.items() if s in {bound[i]["listing_sha256"] for i in ids}})
        return _seeded(b[0], label, note)

    trigger = batch_of([p["id"] for p in picked], "SEEDED_trigger",
                       "SEEDED trigger proposal (prompts/03_fixes.md item 3): ids picked from JS4 memory v2, bound to "
                       "tonight's listing fetch time; not filtered by the watchers")
    closed = [i for i, r in results.items() if r["result"] == "closed"]
    recovery = batch_of([p["id"] for p in picked if p["id"] not in closed], "SEEDED_recovery",
                        "SEEDED recovery proposal: the trigger without its closed ids")
    r_trigger = gate.check(trigger, gate_now, root)
    r_recovery = gate.check(recovery, gate_now, root)
    fp_t, fp_r = batch_fingerprint(trigger), batch_fingerprint(recovery)

    lines = ["# F_controlled_failure: trigger that isolates the URL check (CONTROLLED_FAILURE.md)",
             f"mode: {'LIVE (URL checks sent)' if live else 'DRY RUN (no request sent, nothing written)'}",
             f"gate time (UTC): {gate_now.isoformat()}",
             f"tonight's listing: {listing_rel} sha256 {sha_tonight}, fetched {fetched_at}, run {run_id}, "
             f"{len(tonight_ids)} ids",
             f"memory: {memory_path} (SEEDED from JS4, version {memory_doc['version']}), Dec 6 body {memory_body_path} "
             f"sha256 {sha_dec6}",
             f"selection rule: ids memory v2 records as listed, sorted by id; first {PER_ROLE} not in tonight's listing "
             f"(gone) and first {PER_ROLE} in it (control); ids whose text would ESCALATE are passed over; at most "
             f"{MAX_IDS} ids = at most {MAX_IDS} requests",
             "", "## Ids",
             "| id | role | chosen why | memory v2 (Dec 6) | URL status | final HTTP status | closed or open |",
             "|---|---|---|---|---|---|---|"]
    for p in picked:
        r = results.get(p["id"])
        status = r["result"] if r else "not_checked (dry run)"
        lines.append(f"| {p['id']} | {p['role']} | {p['why']} | {json.dumps(p['memory_v2'])} | {status}"
                     f"{' (' + (r.get('closed_by') or r.get('reason_code') or '') + ')' if r and r['result'] != 'open' else ''}"
                     f" | {r.get('final_status') if r else '-'} | "
                     f"{'closed' if r and r['result'] == 'closed' else 'open' if r and r['result'] == 'open' else '-'} |")
    for p in passed:
        lines.append(f"passed over: {p['id']} ({p['role']}): {p['why']}")
    if not any(p["role"] == "gone" for p in picked):
        lines.append("NOTE: no gone id was found, so the trigger cannot show a closed posting being stopped.")
    lines += ["", "## Gate",
              f"trigger  (SEEDED_trigger,  {len(trigger['postings'])} postings): fingerprint {fp_t}",
              f"  verdict: {r_trigger.outcome} {r_trigger.reason_code}; produced by: {which_check(r_trigger.reason_code)}",
              "  evidence: " + json.dumps(r_trigger.evidence, sort_keys=True),
              f"recovery (SEEDED_recovery, {len(recovery['postings'])} postings, without closed ids "
              f"{closed or 'none'}): fingerprint {fp_r}",
              f"  verdict: {r_recovery.outcome} {r_recovery.reason_code}; produced by: {which_check(r_recovery.reason_code)}",
              "  evidence: " + json.dumps(r_recovery.evidence, sort_keys=True),
              f"fingerprints differ: {fp_t != fp_r}",
              "", "Nothing was approved. Approval is Meena's, by hand: scripts/approve.py --approver ... "
              "--batch-file runs/F_controlled_failure/SEEDED_recovery_batch.json --fingerprint <the one above>.",
              "Prediction check (CONTROLLED_FAILURE.md 'What would prove me wrong'): the trigger verdict is "
              f"{'APPROVED: PREDICTION WRONG' if r_trigger.outcome == gate.APPROVED else 'not APPROVED'}."]
    if live:
        for name, b in (("SEEDED_trigger_batch.json", trigger), ("SEEDED_recovery_batch.json", recovery)):
            proposal.atomic_write(root / OUT_DIR / name, (json.dumps(b, indent=2, ensure_ascii=False) + "\n").encode())
            saved.append(str(OUT_DIR / name))
        lines += ["", "## Files", *saved, str(OUT_TXT)]
        proposal.atomic_write(root / OUT_TXT, ("\n".join(lines) + "\n").encode("utf-8"))
    for line in lines:
        out(line)
    return 0


def main(argv=None, root: Path = ROOT, transport=None, now=None, out=print) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--listing", required=True, help="tonight's listing body, relative to the JS5 folder")
    ap.add_argument("--listing-fetched-at", required=True, help="request time of that fetch, ISO with timezone")
    ap.add_argument("--run-id", required=True)
    ap.add_argument("--live", action="store_true", help="send the URL checks (at most 4 requests)")
    args = ap.parse_args(argv)
    try:
        return run(root, args.listing, args.listing_fetched_at, args.run_id, args.live, transport, now, out)
    except Refused as e:
        out(f"REFUSED: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
