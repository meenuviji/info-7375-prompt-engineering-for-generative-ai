"""Offline tests for the proposal, fingerprint, approve.py and the gate (APPROVAL.md 1-4, 6).

Each test builds its own folder under tmp_path: config/run.json (copied), a test listing body
of TEST-ONLY postings (made up here, never real postings), and runs/approvals.jsonl written
only through scripts/approve.py's main().
"""

import copy
import html
import importlib.util
import json
import shutil
import sys
from datetime import datetime, timedelta
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src import gate, proposal  # noqa: E402
from src.fingerprint import BOUND_FIELDS, batch_fingerprint  # noqa: E402
from src.postings import LoadReport, parse_greenhouse, records_to_postings  # noqa: E402

_spec = importlib.util.spec_from_file_location("approve", ROOT / "scripts" / "approve.py")
approve = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(approve)

FETCHED = datetime.fromisoformat("2026-12-13T01:00:00+00:00")
NOW = FETCHED + timedelta(hours=2)
BODY_REL = "runs/test_listing.body"
APPROVER = "Meena Periasamy"
GOOD_TEXT = ("<p>Write SQL and Python and build dashboards in Tableau.</p>"
             "<p>The annual base salary range for this role is $80,000 - $100,000 USD.</p>")


def job(i: int, text: str = GOOD_TEXT, title: str = "Junior Data Analyst", loc: str = "Austin, Texas, USA") -> dict:
    return {"id": 1000000 + i, "title": title, "location": {"name": loc},
            "absolute_url": f"https://careers.datadoghq.com/detail/{1000000 + i}/", "content": html.escape(text)}


def url_open(pid, minutes=1, result="open", status=200, closed_by=None):
    return {"result": result, "final_status": status, "final_url": f"https://careers.datadoghq.com/detail/{pid}/",
            "request_time": (FETCHED + timedelta(minutes=minutes)).isoformat(), "closed_by": closed_by,
            "reason_code": None}


@pytest.fixture
def root(tmp_path):
    (tmp_path / "config").mkdir()
    shutil.copy(ROOT / "config" / "run.json", tmp_path / "config" / "run.json")
    (tmp_path / "runs").mkdir()
    return tmp_path


def make_proposal(root, jobs, url_checks=None, board="datadog", run_id="20261213T010000Z"):
    body = json.dumps({"jobs": jobs, "meta": {"total": len(jobs)}}).encode("utf-8")
    (root / BODY_REL).write_bytes(body)
    if url_checks is None:
        url_checks = {str(j["id"]): url_open(j["id"]) for j in jobs}
    return proposal.build_proposal(body, url_checks, run_id=run_id, listing_fetched_at=FETCHED.isoformat(),
                                   listing_body_path=BODY_REL, board=board)


def save(root, batch, name="batch.json") -> str:
    path = root / "runs" / name
    path.write_text(json.dumps(batch), encoding="utf-8")
    return str(path)


def do_approve(root, batch, approver=APPROVER, now=NOW, fingerprint=None, name="batch.json") -> int:
    path = save(root, batch, name)
    return approve.main(["--approver", approver, "--batch-file", path,
                         "--fingerprint", fingerprint or batch_fingerprint(batch)], root=root, now=now,
                        out=lambda *a: None)


def one_batch(root, n=3, **kw):
    p = make_proposal(root, [job(i) for i in range(n)], **kw)
    assert len(p["batches"]) == 1 and len(p["batches"][0]["postings"]) == n
    return p["batches"][0]


# --- the proposal ------------------------------------------------------------------------------
def test_proposal_keeps_only_postings_kept_by_both_watchers_and_open(root):
    jobs = [job(0), job(1, loc="London, United Kingdom"), job(2, title="Senior Data Analyst"),
            job(3, text="<p>Write SQL and Python and build dashboards in Tableau.</p>"), job(4), job(5)]
    checks = {str(j["id"]): url_open(j["id"]) for j in jobs}
    checks["1000004"] = url_open(1000004, result="closed", status=404, closed_by="status 404")
    del checks["1000005"]
    p = make_proposal(root, jobs, checks)
    assert p["proposed_ids"] == ["1000000"]
    why = {c["id"]: c["skip_reasons"] for c in p["candidates"]}
    assert any("X3" in r for r in why["1000001"]) and any("B1_location" in r for r in why["1000001"])
    assert any("X1" in r for r in why["1000002"])
    assert any("B3_pay_range" in r for r in why["1000003"])
    assert why["1000004"] == ["url_status closed (status 404)"]
    assert why["1000005"] == ["url_status not_checked (NO_URL_CHECK)"]
    b = p["batches"][0]["postings"][0]
    assert set(b) == set(BOUND_FIELDS)
    assert b["pay_span_text"] == "$80,000 - $100,000 USD" and b["sponsorship_result"] == "not_stated"
    assert p["scope"] == {"board": "datadog", "run_id": "20261213T010000Z", "fetch_date": "2026-12-13",
                          "listing_fetched_at": FETCHED.isoformat()}


# --- fingerprint, and an old approval of a changed batch -----------------------------------------
CHANGES = {"id": "1000099", "title": "Junior Data Analyst II", "location": "Dallas, Texas, USA",
           "absolute_url": "https://careers.datadoghq.com/detail/1/", "pay_span_text": "$81,000 - $100,000 USD",
           "sponsorship_result": "sponsorship_available", "listing_sha256": "0" * 64}


@pytest.mark.parametrize("field", BOUND_FIELDS)
def test_changing_one_bound_field_changes_fingerprint_and_gate_refuses_old_approval(root, field):
    batch = one_batch(root)
    assert do_approve(root, batch) == 0
    assert gate.check(batch, NOW, root).outcome == gate.APPROVED
    changed = copy.deepcopy(batch)
    changed["postings"][1][field] = CHANGES[field]
    assert batch_fingerprint(changed) != batch_fingerprint(batch)
    r = gate.check(changed, NOW, root)
    assert r.outcome == gate.REFUSED
    # id and listing_sha256 no longer point at the bound listing body; the rest is a plain mismatch
    expected = "LISTING_BODY_MISMATCH" if field in ("id", "listing_sha256") else "FINGERPRINT_MISMATCH"
    assert r.reason_code == expected
    if expected == "FINGERPRINT_MISMATCH":
        assert r.evidence["stored"] == [batch_fingerprint(batch)]
        assert r.evidence["recomputed"] == batch_fingerprint(changed)


def test_fingerprint_ignores_posting_order_and_evidence_but_not_scope(root):
    batch = one_batch(root)
    shuffled = copy.deepcopy(batch)
    shuffled["postings"].reverse()
    shuffled["evidence"]["1000000"]["url_check"]["final_status"] = 999
    assert batch_fingerprint(shuffled) == batch_fingerprint(batch)
    moved = copy.deepcopy(batch)
    moved["scope"]["run_id"] = "20261213T020000Z"
    assert batch_fingerprint(moved) != batch_fingerprint(batch)


# --- expired ---------------------------------------------------------------------------------------
def test_expired_approval_is_refused_at_the_24h_boundary(root):
    batch = one_batch(root)
    assert do_approve(root, batch) == 0
    just_before = FETCHED + timedelta(hours=24) - timedelta(microseconds=1)
    assert gate.check(batch, just_before, root).outcome == gate.APPROVED
    r = gate.check(batch, FETCHED + timedelta(hours=24), root)    # data exactly 24 h old: not stale yet
    assert (r.outcome, r.reason_code) == (gate.REFUSED, "EXPIRED")


def test_approval_expires_when_a_newer_run_exists(root):
    batch = one_batch(root)
    assert do_approve(root, batch) == 0
    (root / "runs" / "20261213T005959Z").mkdir()     # started before this fetch: not newer
    assert gate.check(batch, NOW, root).outcome == gate.APPROVED
    (root / "runs" / "20261213T020000Z").mkdir()     # a newer run
    r = gate.check(batch, NOW, root)
    assert (r.outcome, r.reason_code) == (gate.REFUSED, "EXPIRED")
    assert r.evidence["newer_runs"] == ["20261213T020000Z"]


# --- wrong approver --------------------------------------------------------------------------------
@pytest.mark.parametrize("who", ["Claude Code", "meena periasamy", "Meena Periasamy ", ""])
def test_wrong_approver_is_refused(root, who):
    batch = one_batch(root)
    assert do_approve(root, batch, approver=who) == 0
    r = gate.check(batch, NOW, root)
    assert (r.outcome, r.reason_code) == (gate.REFUSED, "WRONG_APPROVER")


# --- scope mismatch --------------------------------------------------------------------------------
def test_scope_mismatch_other_board_is_refused(root):
    batch = one_batch(root, board="otherboard")
    assert do_approve(root, batch) == 0
    r = gate.check(batch, NOW, root)
    assert (r.outcome, r.reason_code) == (gate.REFUSED, "SCOPE_MISMATCH")


def test_scope_mismatch_in_the_record_is_refused(root):
    batch = one_batch(root)
    assert do_approve(root, batch) == 0
    path = root / gate.APPROVALS_FILE
    rec = json.loads(path.read_text())
    rec["scope"]["run_id"] = "20261212T010000Z"      # a record edited after approve.py wrote it
    path.write_text(json.dumps(rec) + "\n")
    r = gate.check(batch, NOW, root)
    assert (r.outcome, r.reason_code) == (gate.REFUSED, "SCOPE_MISMATCH")


def test_scope_mismatch_fetch_date_is_refused(root):
    batch = one_batch(root)
    batch["scope"]["fetch_date"] = "2026-12-12"
    assert do_approve(root, batch) == 0
    r = gate.check(batch, NOW, root)
    assert (r.outcome, r.reason_code) == (gate.REFUSED, "SCOPE_MISMATCH")


# --- stale data ------------------------------------------------------------------------------------
def test_data_older_than_24h_is_deferred_even_with_a_valid_approval(root):
    batch = one_batch(root)
    assert do_approve(root, batch) == 0
    r = gate.check(batch, FETCHED + timedelta(hours=24, seconds=1), root)
    assert (r.outcome, r.reason_code) == (gate.DEFERRED, "STALE_DATA")
    assert r.evidence["stale"][0]["what"] == "listing fetch"


def test_stale_url_check_alone_is_deferred(root):
    batch = one_batch(root)
    batch["evidence"]["1000001"]["url_check"]["request_time"] = (NOW - timedelta(hours=25)).isoformat()
    r = gate.check(batch, NOW, root)
    assert (r.outcome, r.reason_code) == (gate.DEFERRED, "STALE_DATA")
    assert [s["what"] for s in r.evidence["stale"]] == ["URL check of 1000001"]


# --- attention budget --------------------------------------------------------------------------------
def test_eleven_postings_are_split_into_10_and_1_sorted_by_id(root):
    p = make_proposal(root, [job(i) for i in reversed(range(11))])
    sizes = [len(b["postings"]) for b in p["batches"]]
    assert sizes == [10, 1]
    assert [b["batch_count"] for b in p["batches"]] == [2, 2]
    ids = [q["id"] for b in p["batches"] for q in b["postings"]]
    assert ids == [str(1000000 + i) for i in range(11)]
    assert p["batches"][0]["fingerprint_at_build"] != p["batches"][1]["fingerprint_at_build"]
    for b in p["batches"]:
        assert do_approve(root, b) == 0
        assert gate.check(b, NOW, root).outcome == gate.APPROVED   # each batch needs its own approval


def test_unsplit_batch_of_11_is_deferred(root):
    p = make_proposal(root, [job(i) for i in range(11)])
    big = proposal.split_into_batches(p["scope"], [q for b in p["batches"] for q in b["postings"]],
                                      {**p["batches"][0]["evidence"], **p["batches"][1]["evidence"]},
                                      p["listing_bodies"], budget=11)[0]
    assert len(big["postings"]) == 11
    assert do_approve(root, big) == 0
    r = gate.check(big, NOW, root)
    assert (r.outcome, r.reason_code) == (gate.DEFERRED, "OVER_ATTENTION_BUDGET")


def test_fourth_batch_is_deferred(root):
    p = make_proposal(root, [job(i) for i in range(31)])
    assert [len(b["postings"]) for b in p["batches"]] == [10, 10, 10, 1]
    fourth = p["batches"][3]
    assert do_approve(root, fourth) == 0
    r = gate.check(fourth, NOW, root)
    assert (r.outcome, r.reason_code) == (gate.DEFERRED, "BEYOND_BATCH_LIMIT")
    assert do_approve(root, p["batches"][2], name="b3.json") == 0
    assert gate.check(p["batches"][2], NOW, root).outcome == gate.APPROVED


def test_edited_batch_index_in_saved_file_is_refused_as_fingerprint_mismatch(root):
    p = make_proposal(root, [job(i) for i in range(31)])
    fourth = p["batches"][3]
    assert do_approve(root, fourth, name="batch_4.json") == 0     # recorded, but batch 4 is DEFERRED
    assert gate.check(fourth, NOW, root).reason_code == "BEYOND_BATCH_LIMIT"
    path = root / "runs" / "batch_4.json"
    saved = json.loads(path.read_text())
    saved["batch_index"] = 1                                       # relabel to get past the 3-batch limit
    path.write_text(json.dumps(saved))
    edited = json.loads(path.read_text())
    assert batch_fingerprint(edited) != batch_fingerprint(fourth)
    r = gate.check(edited, NOW, root)
    assert (r.outcome, r.reason_code) == (gate.REFUSED, "FINGERPRINT_MISMATCH")
    assert r.evidence["stored"] == [batch_fingerprint(fourth)]
    assert r.evidence["recomputed"] == batch_fingerprint(edited)


# --- escalation ------------------------------------------------------------------------------------
def test_security_clearance_is_escalated(root):
    text = GOOD_TEXT + "<p>Applicants must hold an active security clearance.</p>"
    p = make_proposal(root, [job(0), job(1, text=text)])
    batch = p["batches"][0]
    assert [q["id"] for q in batch["postings"]] == ["1000000", "1000001"]   # the watchers do not stop it
    assert do_approve(root, batch) == 0
    r = gate.check(batch, NOW, root)
    assert (r.outcome, r.reason_code) == (gate.ESCALATED, "SECURITY_CLEARANCE")
    assert [e["id"] for e in r.evidence["security_clearance"]] == ["1000001"]


def test_sponsorship_wording_outside_o12_is_escalated(root):
    text = GOOD_TEXT + "<p>We cannot provide visa support for this position.</p>"
    jobs = [job(0), job(1, text=text)]
    body = json.dumps({"jobs": jobs, "meta": {"total": 2}}).encode()
    (root / BODY_REL).write_bytes(body)
    sha = proposal.sha256(body)
    posts = records_to_postings(parse_greenhouse("datadog", json.loads(body)), LoadReport())
    bound = [proposal._bound_posting(q, j, sha) for q, j in zip(posts, jobs)]
    assert bound[1]["sponsorship_result"] == "Not checked"   # Watcher B would say cannot_tell
    scope = {"board": "datadog", "run_id": "20261213T010000Z", "fetch_date": "2026-12-13",
             "listing_fetched_at": FETCHED.isoformat()}
    evidence = {q["id"]: {"url_check": url_open(q["id"])} for q in bound}
    batch = proposal.split_into_batches(scope, bound, evidence, {sha: BODY_REL})[0]
    assert do_approve(root, batch) == 0
    r = gate.check(batch, NOW, root)
    assert (r.outcome, r.reason_code) == (gate.ESCALATED, "SPONSORSHIP_WORDING")
    assert r.evidence["sponsorship_wording"][0]["id"] == "1000001"


# --- URL status --------------------------------------------------------------------------------------
@pytest.mark.parametrize("closed", [
    {"result": "closed", "final_status": 404, "closed_by": "status 404"},
    {"result": "closed", "final_status": 200, "closed_by": "final path differs from requested path"},
    {"result": "closed", "final_status": 200, "closed_by": "marker 'no longer accepting applications'"},
])
def test_batch_with_a_closed_posting_is_never_approved(root, closed):
    batch = one_batch(root)
    assert do_approve(root, batch) == 0
    assert gate.check(batch, NOW, root).outcome == gate.APPROVED
    recheck = {**url_open(1000001, minutes=90), **closed}
    rechecked = proposal.apply_url_checks(batch, {"1000001": recheck})
    assert batch_fingerprint(rechecked) == batch_fingerprint(batch)   # same approval still matches
    for now in (NOW, FETCHED + timedelta(hours=23)):
        r = gate.check(rechecked, now, root)
        assert r.outcome != gate.APPROVED
        assert (r.outcome, r.reason_code) == (gate.REFUSED, "URL_CLOSED")
        assert r.evidence["closed"][0]["id"] == "1000001"
        assert r.evidence["closed"][0]["final_status"] == closed["final_status"]


def test_unchecked_or_early_url_check_is_deferred(root):
    batch = one_batch(root)
    assert do_approve(root, batch) == 0
    unchecked = proposal.apply_url_checks(batch, {"1000002": {"result": "not_checked", "reason_code": "HTTP_429",
                                                              "request_time": NOW.isoformat()}})
    r = gate.check(unchecked, NOW, root)
    assert (r.outcome, r.reason_code) == (gate.DEFERRED, "URL_NOT_CHECKED")
    early = copy.deepcopy(batch)
    early["evidence"]["1000002"]["url_check"]["request_time"] = (FETCHED - timedelta(minutes=5)).isoformat()
    r = gate.check(early, NOW, root)
    assert (r.outcome, r.reason_code) == (gate.DEFERRED, "URL_CHECK_BEFORE_LISTING")


# --- APPROVED only with a matching approve.py record --------------------------------------------------
def test_approved_only_with_a_matching_approve_py_record(root):
    batch = one_batch(root)
    approvals = root / gate.APPROVALS_FILE
    r = gate.check(batch, NOW, root)
    assert (r.outcome, r.reason_code) == (gate.REFUSED, "NO_APPROVAL")
    assert not approvals.exists()                            # the gate never writes
    assert do_approve(root, batch, fingerprint="f" * 64) == 1  # approve.py refuses a fingerprint it did not see
    assert not approvals.exists()
    assert gate.check(batch, NOW, root).outcome == gate.REFUSED
    other = one_batch(root, n=2)                              # approve a different batch (same scope)
    assert do_approve(root, other, name="other.json") == 0
    batch = one_batch(root)                                   # rebuild (the body file was rewritten)
    r = gate.check(batch, NOW, root)
    assert (r.outcome, r.reason_code) == (gate.REFUSED, "FINGERPRINT_MISMATCH")
    assert do_approve(root, batch) == 0
    lines = approvals.read_text().splitlines()
    assert len(lines) == 2
    rec = json.loads(lines[-1])
    assert set(rec) == {"approver", "fingerprint", "scope", "approved_at", "expires_at"}
    assert rec["expires_at"] == (FETCHED + timedelta(hours=24)).isoformat()
    r = gate.check(batch, NOW, root)
    assert (r.outcome, r.reason_code) == (gate.APPROVED, "APPROVAL_VALID")
    assert r.evidence["approval"]["fingerprint"] == batch_fingerprint(batch)
    assert approvals.read_text().splitlines() == lines          # still unchanged by the gate


def test_empty_proposal_is_refused_even_with_an_approval(root):
    # prompts/03_fixes.md item 2: REFUSED EMPTY_PROPOSAL, checked before the data age
    p = make_proposal(root, [job(0, loc="London, United Kingdom")])
    assert p["proposed_ids"] == [] and len(p["batches"]) == 1
    empty = p["batches"][0]
    assert do_approve(root, empty) == 0
    for now in (NOW, FETCHED + timedelta(days=7)):          # fresh and stale alike
        r = gate.check(empty, now, root)
        assert (r.outcome, r.reason_code) == (gate.REFUSED, "EMPTY_PROPOSAL")
        assert r.evidence["detail"] == "a yes to nothing is not a yes to something specific"


def test_empty_proposal_still_writes_a_batch_file_and_never_overwrites(root):
    p = make_proposal(root, [job(0, loc="London, United Kingdom")])
    paths = proposal.write_batches(p, root / "runs" / "proposals" / "empty")
    assert [x.name for x in paths] == ["batch_1.json"]
    saved = json.loads(paths[0].read_text())
    assert saved["postings"] == [] and saved["batch_index"] == 1
    assert gate.check(saved, NOW, root).reason_code == "EMPTY_PROPOSAL"
    with pytest.raises(FileExistsError):
        proposal.write_batches(p, root / "runs" / "proposals" / "empty")


def test_tampered_listing_body_is_refused(root):
    batch = one_batch(root)
    assert do_approve(root, batch) == 0
    (root / BODY_REL).write_bytes((root / BODY_REL).read_bytes() + b" ")
    r = gate.check(batch, NOW, root)
    assert (r.outcome, r.reason_code) == (gate.REFUSED, "LISTING_BODY_MISMATCH")


def test_gate_returns_exactly_one_known_outcome(root):
    batch = one_batch(root)
    for now in (NOW, FETCHED + timedelta(days=3)):
        r = gate.check(batch, now, root)
        assert r.outcome in gate.OUTCOMES and isinstance(r.reason_code, str) and r.reason_code
