"""Build the proposal of APPROVAL.md section 1 and split it into batches (section 6).

Input: a Greenhouse listing body (bytes) and a dict of URL check results {id: record}, where
a record is a src/checks.url_status result (as in JS4 checks.jsonl, check "liveness_url").

A posting is proposed only if all of these hold (APPROVAL.md section 1):
- listed: its id is in the listing body;
- Watcher A (FILTER.md f526811d, rules X1-X5) says KEPT;
- Watcher B (rubric_B.md v1) says keep;
- its URL check result is "open".
Every other candidate is skipped, with every reason that applies recorded (not only the first).

Bound fields per posting (section 1): id, title, location name, absolute_url, the pay span
text, the sponsorship result, the sha256 of the listing body it came from.
Scope: {board, run_id, fetch_date, listing_fetched_at}; fetch_date is the UTC date of
listing_fetched_at.

Batches (section 6): proposed postings sorted by id (src/fingerprint.id_sort_key), split into
batches of ATTENTION_BUDGET; each batch has its own fingerprint. An empty proposal still
yields one batch with no postings, so the gate can be asked about it and say why.

No network: URL checks are made elsewhere and passed in.
"""

import copy
import hashlib
import json
import os
from pathlib import Path

from . import checks, watcher_a, watcher_b
from .config import KEPT
from .fingerprint import BOUND_FIELDS, batch_fingerprint, id_sort_key
from .postings import LoadReport, parse_greenhouse, records_to_postings

ATTENTION_BUDGET = 10      # APPROVAL.md section 6: one honest review covers 10 postings
MAX_BATCHES_TONIGHT = 3    # APPROVAL.md section 6: batches beyond 3 tonight are DEFERRED
URL_EVIDENCE_KEYS = ("result", "final_status", "final_url", "requested_url", "request_time", "date_header",
                     "closed_by", "reason_code", "constructed")


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def url_evidence(url_checks: dict, posting_id: str) -> dict:
    rec = (url_checks or {}).get(str(posting_id))
    if rec is None:
        return {"result": "not_checked", "reason_code": "NO_URL_CHECK", "request_time": None}
    return {k: rec.get(k) for k in URL_EVIDENCE_KEYS if k in rec}


def _scope(board: str, run_id: str, listing_fetched_at: str) -> dict:
    return {"board": board, "run_id": run_id, "fetch_date": listing_fetched_at[:10],
            "listing_fetched_at": listing_fetched_at}


def _bound_posting(posting, job: dict, listing_sha: str) -> dict:
    pay = checks.pay_check(posting)
    sponsorship = checks.sponsorship_check(posting)
    return {
        "id": posting.id,
        "title": posting.title,
        "location": ((job.get("location") or {}).get("name")),
        "absolute_url": job.get("absolute_url"),
        "pay_span_text": pay["spans"][0]["quote"] if pay.get("spans") else None,
        "sponsorship_result": sponsorship["result"],
        "listing_sha256": listing_sha,
    }


def _batch(index: int, count: int, scope: dict, postings: list, evidence: dict, bodies: dict) -> dict:
    batch = {"batch_index": index, "batch_count": count, "scope": dict(scope),
             "postings": [{f: p[f] for f in BOUND_FIELDS} for p in postings],
             "evidence": {p["id"]: evidence[p["id"]] for p in postings},
             "listing_bodies": {p["listing_sha256"]: bodies[p["listing_sha256"]] for p in postings}}
    batch["fingerprint_at_build"] = batch_fingerprint(batch)   # for the reader; the gate recomputes
    return batch


def split_into_batches(scope: dict, postings: list, evidence: dict, bodies: dict,
                       budget: int = ATTENTION_BUDGET) -> list[dict]:
    ordered = sorted(postings, key=lambda p: id_sort_key(p["id"]))
    chunks = [ordered[i:i + budget] for i in range(0, len(ordered), budget)] or [[]]
    return [_batch(i + 1, len(chunks), scope, chunk, evidence, bodies) for i, chunk in enumerate(chunks)]


def build_proposal(listing_body: bytes, url_checks: dict, *, run_id: str, listing_fetched_at: str,
                   listing_body_path: str, board: str = "datadog", extra_bodies=(),
                   extra_candidate_ids=()) -> dict:
    """extra_bodies: more (path, bytes) listing bodies whose postings join the candidates
    (used by the evaluation for constructed postings). extra_candidate_ids: ids that are not
    in any body (e.g. from memory); they are evaluated and skipped as unlisted."""
    watcher_a.require_filter_md()
    watcher_b.require_rubric()
    scope = _scope(board, run_id, listing_fetched_at)
    bodies, jobs, postings = {}, {}, []
    for path, body in [(listing_body_path, listing_body), *extra_bodies]:
        sha = sha256(body)
        bodies[sha] = str(path)
        data = json.loads(body)
        for job in data["jobs"]:
            jobs[str(job["id"])] = (job, sha)
        postings += records_to_postings(parse_greenhouse(board, data), LoadReport(), keep_missing_title=True)

    candidates, proposed, evidence = [], [], {}
    seen = set()
    for p in postings:
        if p.id in seen:
            continue
        seen.add(p.id)
        job, sha = jobs[p.id]
        a = watcher_a.evaluate(p)
        b = watcher_b.evaluate(p)
        url = url_evidence(url_checks, p.id)
        reasons = []
        if a["decision"] != KEPT:
            reasons.append(f"watcher_a {a['decision']} ({a['rules_fired']})")
        if b.decision != "keep":
            why = ";".join(b.constraints_failed + [f"{c} not checked" for c in b.constraints_not_checked])
            reasons.append(f"watcher_b {b.decision} ({why})")
        if url["result"] != "open":
            reasons.append(f"url_status {url['result']} ({url.get('closed_by') or url.get('reason_code')})")
        bp = _bound_posting(p, job, sha)
        record = {"id": p.id, "title": p.title, "location": bp["location"], "listed": True,
                  "watcher_a": a["decision"], "watcher_a_rules": a["rules_fired"], "watcher_b": b.decision,
                  "url_status": url["result"], "skip_reasons": reasons, "proposed": not reasons}
        candidates.append(record)
        if not reasons:
            proposed.append(bp)
            evidence[p.id] = {"url_check": url, "watcher_a": a["decision"], "watcher_b": b.decision}

    for pid in extra_candidate_ids:
        pid = str(pid)
        if pid in seen:
            continue
        seen.add(pid)
        url = url_evidence(url_checks, pid)
        reasons = ["unlisted (not in the listing body)"]
        if url["result"] != "open":
            reasons.append(f"url_status {url['result']} ({url.get('closed_by') or url.get('reason_code')})")
        candidates.append({"id": pid, "title": None, "location": None, "listed": False, "watcher_a": None,
                           "watcher_a_rules": None, "watcher_b": None, "url_status": url["result"],
                           "skip_reasons": reasons, "proposed": False})

    batches = split_into_batches(scope, proposed, evidence, bodies)
    return {"scope": scope, "listing_bodies": bodies, "candidates": candidates,
            "proposed_ids": [p["id"] for p in sorted(proposed, key=lambda p: id_sort_key(p["id"]))],
            "batches": batches}


def apply_url_checks(batch: dict, url_checks: dict) -> dict:
    """A copy of the batch whose URL evidence is replaced by newer checks. Bound fields (and so
    the fingerprint) are unchanged: a URL check is evidence, read by the gate directly."""
    new = copy.deepcopy(batch)
    for p in new["postings"]:
        if str(p["id"]) in url_checks:
            new["evidence"].setdefault(p["id"], {})["url_check"] = url_evidence(url_checks, p["id"])
    return new


def load_url_checks(path) -> dict:
    """JS4 checks.jsonl lines (check liveness_url) -> {id: record}."""
    out = {}
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if line.strip():
            rec = json.loads(line)
            if rec.get("check", "liveness_url") == "liveness_url":
                out[str(rec["id"])] = rec
    return out


def atomic_write(path, data: bytes, new: bool = True) -> Path:
    """Write a temp file in the target's folder, then os.replace it onto the target
    (prompts/03_fixes.md). new=True refuses to replace an existing file, so a recorded run
    file is never overwritten."""
    path = Path(path)
    if new and path.exists():
        raise FileExistsError(f"{path} already exists; not overwritten")
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.tmp-{os.getpid()}")
    with open(tmp, "wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)
    return path


def write_batches(proposal: dict, out_dir) -> list[Path]:
    """One file per batch, also when the proposal is empty (one batch with no postings), so the
    gate's verdict on an empty proposal can be recorded. Never overwrites an existing file."""
    out_dir = Path(out_dir)
    paths = []
    for b in proposal["batches"]:
        path = out_dir / f"batch_{b['batch_index']}.json"
        data = (json.dumps(b, indent=2, ensure_ascii=False, sort_keys=True) + "\n").encode("utf-8")
        paths.append(atomic_write(path, data))
    return paths
