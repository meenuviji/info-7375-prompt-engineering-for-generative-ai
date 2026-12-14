"""The gate: does an approval count for this batch right now? (APPROVAL.md sections 2 and 4)

check(batch, now) returns exactly one GateResult: APPROVED, REFUSED, DEFERRED or ESCALATED,
with a reason code and evidence. The gate never writes anything and has no way to approve on
its own: APPROVED needs a record in runs/approvals.jsonl, which only scripts/approve.py writes.

Order of the checks (the first one that fires decides):
 1. REFUSED   MALFORMED_BATCH           a bound or scope field is missing (no fingerprint)
    REFUSED   EMPTY_PROPOSAL            no postings: "a yes to nothing is not a yes to something
                                        specific" (prompts/03_fixes.md item 2; checked before the
                                        data age, so an empty proposal is refused whatever its age)
 2. DEFERRED  BEYOND_BATCH_LIMIT        batch_index > 3 (section 6: batches beyond 3 tonight)
    DEFERRED  OVER_ATTENTION_BUDGET     more than 10 postings in the batch (section 6)
 3. DEFERRED  STALE_DATA                the listing fetch, or any posting's URL check, is more
                                        than 24 hours old at `now` (sections 2 and 4)
 4. (removed 2026-12-13, prompts/03_fixes.md: was DEFERRED EMPTY_BATCH; now EMPTY_PROPOSAL in 1)
 5. REFUSED   LISTING_BODY_MISMATCH     a listing body named by the batch is missing, its sha256
                                        differs from the bound listing_sha256, or the posting is
                                        not in it (the gate cannot re-read what it would approve)
 6. ESCALATED SPONSORSHIP_WORDING       sponsorship wording outside the O12 phrase list (bound
                                        sponsorship_result "Not checked", or re-derived from the
                                        listing body)
    ESCALATED SECURITY_CLEARANCE        the posting text mentions a security clearance
 7. REFUSED   URL_CLOSED                a posting's URL check says closed (404/410, redirect
                                        away, or a closed marker)
    DEFERRED  URL_NOT_CHECKED           a posting has no usable URL check (not_checked)
    DEFERRED  URL_CHECK_BEFORE_LISTING  a URL check was made before the listing fetch
 8. REFUSED   SCOPE_MISMATCH            the batch's board is not config/run.json's board, or its
                                        fetch_date is not the date of listing_fetched_at
 9. the approval predicate, over the records in runs/approvals.jsonl:
    REFUSED   NO_APPROVAL               no record has this fingerprint or this scope
    REFUSED   FINGERPRINT_MISMATCH      records exist for this scope, none with this fingerprint
    for records whose fingerprint matches, each is judged:
              WRONG_APPROVER            approver is not Meena Periasamy
              SCOPE_MISMATCH            the record's scope differs from the batch's scope
              EXPIRED                   now >= the record's expires_at, or now >= listing fetch
                                        + 24 h, or a newer run exists (section 1, Expiry)
    APPROVED  APPROVAL_VALID            some matching record passes every judgement
    otherwise REFUSED with the reason of the most recent matching record.
"""

import json
import re
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta
from pathlib import Path

from . import checks, runconfig
from .fingerprint import FingerprintError, SCOPE_FIELDS, batch_fingerprint
from .postings import LoadReport, parse_greenhouse, records_to_postings
from .proposal import ATTENTION_BUDGET, MAX_BATCHES_TONIGHT, sha256

ROOT = Path(__file__).resolve().parent.parent
APPROVALS_FILE = Path("runs") / "approvals.jsonl"
APPROVER = "Meena Periasamy"          # APPROVAL.md: the only person allowed to approve
MAX_AGE = timedelta(hours=24)         # APPROVAL.md sections 1, 2, 4
RUN_ID = re.compile(r"^\d{8}T\d{6}Z$")
CLEARANCE = re.compile(r"\bclearances?\b|\bTS/SCI\b|\bclearable\b|\bpublic\s+trust\s+(?:clearance|position)\b",
                       re.IGNORECASE)

APPROVED, REFUSED, DEFERRED, ESCALATED = "APPROVED", "REFUSED", "DEFERRED", "ESCALATED"
OUTCOMES = (APPROVED, REFUSED, DEFERRED, ESCALATED)


@dataclass(frozen=True)
class GateResult:
    outcome: str
    reason_code: str
    evidence: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return asdict(self)


def parse_time(value: str) -> datetime:
    t = datetime.fromisoformat(value)
    if t.tzinfo is None:
        raise ValueError(f"time without a timezone: {value!r}")
    return t


def expires_at(scope: dict) -> datetime:
    """APPROVAL.md section 1: 24 hours after the listing fetch time (the newer-run part of
    the expiry is checked by the gate, because it is not known when the approval is written)."""
    return parse_time(scope["listing_fetched_at"]) + MAX_AGE


def read_approvals(root: Path = ROOT) -> tuple[list[dict], list[str]]:
    path = Path(root) / APPROVALS_FILE
    records, bad = [], []
    if not path.exists():
        return records, bad
    for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            rec = json.loads(line)
            if not all(k in rec for k in ("approver", "fingerprint", "scope", "approved_at", "expires_at")):
                raise ValueError("missing keys")
            records.append(rec)
        except ValueError as e:
            bad.append(f"{APPROVALS_FILE} line {n}: {e}")
    return records, bad


def newer_runs(scope: dict, root: Path = ROOT) -> list[str]:
    """Run folders under runs/ (named YYYYMMDDTHHMMSSZ) that started after this listing fetch."""
    runs_dir = Path(root) / "runs"
    if not runs_dir.is_dir():
        return []
    fetched = parse_time(scope["listing_fetched_at"])
    out = []
    for d in runs_dir.iterdir():
        if d.is_dir() and RUN_ID.match(d.name) and d.name != scope["run_id"]:
            started = datetime.strptime(d.name, "%Y%m%dT%H%M%SZ").replace(tzinfo=fetched.tzinfo)
            if started > fetched:
                out.append(d.name)
    return sorted(out)


def _descriptions(batch: dict, root: Path):
    """{id: description text} re-read from the listing bodies the batch names, or a problem."""
    texts, problems = {}, []
    by_sha: dict[str, dict] = {}
    for sha, rel in (batch.get("listing_bodies") or {}).items():
        path = Path(root) / rel
        if not path.exists():
            problems.append(f"listing body {rel} is missing")
            continue
        body = path.read_bytes()
        if sha256(body) != sha:
            problems.append(f"listing body {rel} has sha256 {sha256(body)}, the batch binds {sha}")
            continue
        posts = records_to_postings(parse_greenhouse(batch["scope"]["board"], json.loads(body)), LoadReport(),
                                    keep_missing_title=True)
        by_sha[sha] = {p.id: p for p in posts}
    for p in batch["postings"]:
        sha = p["listing_sha256"]
        if sha not in (batch.get("listing_bodies") or {}):
            problems.append(f"posting {p['id']}: no listing body is named for sha256 {sha}")
        elif sha in by_sha:
            if str(p["id"]) in by_sha[sha]:
                texts[str(p["id"])] = by_sha[sha][str(p["id"])]
            else:
                problems.append(f"posting {p['id']} is not in listing body {batch['listing_bodies'][sha]}")
    return texts, problems


def check(batch: dict, now: datetime, root: Path = ROOT) -> GateResult:
    root = Path(root)
    if now.tzinfo is None:
        raise ValueError("now must be timezone-aware")

    # 1. a fingerprint must be computable
    try:
        fp = batch_fingerprint(batch)
    except FingerprintError as e:
        return GateResult(REFUSED, "MALFORMED_BATCH", {"detail": str(e)})
    scope = batch["scope"]
    postings = batch["postings"]
    ids = [str(p["id"]) for p in postings]
    base = {"fingerprint": fp, "batch_index": batch.get("batch_index"), "postings": len(postings),
            "scope": {k: scope[k] for k in SCOPE_FIELDS}, "now": now.isoformat()}

    # 1b. an empty proposal is refused (prompts/03_fixes.md item 2)
    if not postings:
        return GateResult(REFUSED, "EMPTY_PROPOSAL",
                          {**base, "detail": "a yes to nothing is not a yes to something specific"})

    # 2. attention budget (section 6)
    index = batch.get("batch_index")
    if not isinstance(index, int) or index < 1:
        return GateResult(REFUSED, "MALFORMED_BATCH", {**base, "detail": f"batch_index {index!r}"})
    if index > MAX_BATCHES_TONIGHT:
        return GateResult(DEFERRED, "BEYOND_BATCH_LIMIT",
                          {**base, "detail": f"batch {index} of {batch.get('batch_count')}; only "
                                             f"{MAX_BATCHES_TONIGHT} batches are reviewed tonight"})
    if len(postings) > ATTENTION_BUDGET:
        return GateResult(DEFERRED, "OVER_ATTENTION_BUDGET",
                          {**base, "detail": f"{len(postings)} postings > attention budget {ATTENTION_BUDGET}; "
                                             f"split into batches of {ATTENTION_BUDGET}"})

    # 3. data age (sections 2 and 4)
    fetched = parse_time(scope["listing_fetched_at"])
    stale = []
    if now - fetched > MAX_AGE:
        stale.append({"what": "listing fetch", "time": scope["listing_fetched_at"], "age_hours":
                      round((now - fetched).total_seconds() / 3600, 2)})
    evidence = batch.get("evidence") or {}
    for pid in ids:
        t = ((evidence.get(pid) or {}).get("url_check") or {}).get("request_time")
        if t and now - parse_time(t) > MAX_AGE:
            stale.append({"what": f"URL check of {pid}", "time": t,
                          "age_hours": round((now - parse_time(t)).total_seconds() / 3600, 2)})
    if stale:
        return GateResult(DEFERRED, "STALE_DATA", {**base, "max_age_hours": 24, "stale": stale,
                                                   "detail": "refresh the listing and URL checks first"})

    # 5. the gate re-reads the listing bodies it would approve
    texts, problems = _descriptions(batch, root)
    if problems:
        return GateResult(REFUSED, "LISTING_BODY_MISMATCH", {**base, "problems": problems})

    # 6. escalation (section 4): sponsorship wording outside O12, or a security clearance
    sponsorship, clearance = [], []
    for p in postings:
        pid = str(p["id"])
        rederived = checks.sponsorship_check(texts[pid])
        if p["sponsorship_result"] == "Not checked" or rederived["result"] == "Not checked":
            sponsorship.append({"id": pid, "bound": p["sponsorship_result"], "rederived": rederived["result"],
                                "spans": rederived.get("spans", [])})
        m = CLEARANCE.search(texts[pid].description)
        if m:
            clearance.append({"id": pid, "quote": texts[pid].description[max(0, m.start() - 60):m.end() + 60]})
    if sponsorship or clearance:
        reason = "SPONSORSHIP_WORDING" if sponsorship else "SECURITY_CLEARANCE"
        return GateResult(ESCALATED, reason, {**base, "sponsorship_wording": sponsorship,
                                              "security_clearance": clearance,
                                              "detail": "a person must read these in context, outside this batch"})

    # 7. every posting's URL check must say open (CONTROLLED_FAILURE.md)
    closed, unchecked, early = [], [], []
    for pid in ids:
        url = (evidence.get(pid) or {}).get("url_check") or {"result": "not_checked", "reason_code": "NO_URL_CHECK"}
        rec = {"id": pid, **{k: url.get(k) for k in ("result", "final_status", "final_url", "closed_by",
                                                     "reason_code", "request_time")}}
        if url.get("result") == "closed":
            closed.append(rec)
        elif url.get("result") != "open" or not url.get("request_time"):
            unchecked.append(rec)
        elif parse_time(url["request_time"]) < fetched:
            early.append(rec)
    if closed:
        return GateResult(REFUSED, "URL_CLOSED", {**base, "closed": closed,
                                                   "detail": "rebuild the proposal without the closed postings"})
    if unchecked:
        return GateResult(DEFERRED, "URL_NOT_CHECKED", {**base, "not_checked": unchecked})
    if early:
        return GateResult(DEFERRED, "URL_CHECK_BEFORE_LISTING", {**base, "checks": early})

    # 8. scope against the run config
    board = runconfig.load(root / "config" / "run.json").board
    if scope["board"] != board or scope["fetch_date"] != fetched.date().isoformat():
        return GateResult(REFUSED, "SCOPE_MISMATCH",
                          {**base, "detail": f"batch board {scope['board']!r} (config: {board!r}), fetch_date "
                                             f"{scope['fetch_date']!r} (listing fetched {fetched.date()})"})

    # 9. the approval predicate (section 2)
    records, bad = read_approvals(root)
    base["unreadable_approval_lines"] = bad
    matching = [r for r in records if r["fingerprint"] == fp]
    if not matching:
        same_scope = [r for r in records if r["scope"] == base["scope"]]
        if same_scope:
            return GateResult(REFUSED, "FINGERPRINT_MISMATCH",
                              {**base, "recomputed": fp, "stored": [r["fingerprint"] for r in same_scope],
                               "detail": "an approval exists for this scope, but for different postings"})
        return GateResult(REFUSED, "NO_APPROVAL", {**base, "detail": f"no record in {APPROVALS_FILE} "
                                                                     "has this fingerprint or this scope"})
    newer = newer_runs(scope, root)
    hard_expiry = expires_at(scope)
    judged = []
    for r in matching:
        reasons = []
        if r["approver"] != APPROVER:
            reasons.append("WRONG_APPROVER")
        if r["scope"] != base["scope"]:
            reasons.append("SCOPE_MISMATCH")
        if now >= parse_time(r["expires_at"]) or now >= hard_expiry or newer:
            reasons.append("EXPIRED")
        judged.append({"record": r, "reasons": reasons})
    valid = [j for j in judged if not j["reasons"]]
    detail = {**base, "records_judged": judged, "newer_runs": newer, "expiry_from_listing": hard_expiry.isoformat()}
    if valid:
        return GateResult(APPROVED, "APPROVAL_VALID", {**detail, "approval": valid[-1]["record"]})
    latest = max(judged, key=lambda j: j["record"]["approved_at"])
    return GateResult(REFUSED, latest["reasons"][0], detail)
