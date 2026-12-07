"""Offline tests for src/fetch_url.py, src/checks.py, src/watcher_b.py and summary_recount.
Every network response is a fixture served by FakeTransport; nothing is fetched."""

import csv
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src import checks, runconfig, watcher_b  # noqa: E402
from src.fetch import Response, TransportError  # noqa: E402
from src.fetch_url import BudgetExceeded, fetch_url  # noqa: E402
from src.memory import derive_status  # noqa: E402
from src.postings import Posting  # noqa: E402
from src.store import VersionedStore  # noqa: E402

POST = "https://careers.datadoghq.com/detail/123/"
MARKERS = checks.load_markers()
CFG = runconfig.load()


class FakeTransport:
    def __init__(self, responses):
        self.responses = responses          # url -> Response | TransportError
        self.calls = []

    def get(self, url, timeout):
        self.calls.append((url, timeout))
        r = self.responses[url]
        if isinstance(r, Exception):
            raise r
        return r


def page(text="<html><body><h1>Data Engineer</h1><p>Apply now</p></body></html>", status=200, **headers):
    return Response(status, text.encode(), {"Date": "Sun, 06 Dec 2026 20:00:00 GMT", **headers})


def redirect(to, status=302):
    return Response(status, b"", {"Location": to, "Date": "Sun, 06 Dec 2026 20:00:00 GMT"})


def status_of(responses, url=POST):
    t = FakeTransport(responses)
    fetch = fetch_url(url, CFG, transport=t)
    return checks.url_status(fetch, MARKERS), fetch, t


# --- fetch_url ---------------------------------------------------------------------------------
def test_fetch_records_chain_final_url_status_date_and_request_time_with_config_timeout():
    res, fetch, t = status_of({POST: redirect("/detail/123"), "https://careers.datadoghq.com/detail/123": page()})
    assert [c["url"] for c in fetch.chain] == [POST, "https://careers.datadoghq.com/detail/123"]
    assert [c["status"] for c in fetch.chain] == [302, 200]
    assert fetch.final_url == "https://careers.datadoghq.com/detail/123" and fetch.final_status == 200
    assert fetch.date_header == "Sun, 06 Dec 2026 20:00:00 GMT" and fetch.request_time
    assert all(timeout == CFG.request_timeout_seconds == 10 for _, timeout in t.calls)
    assert res["result"] == "open"          # one trailing slash is ignored in the path comparison


def test_redirect_to_host_not_on_allow_list_stops_with_policy_denied_and_no_request():
    res, fetch, t = status_of({POST: redirect("https://jobs.example.com/search?q=data")})
    assert res["result"] == "not_checked" and res["reason_code"] == "POLICY_DENIED"
    assert [u for u, _ in t.calls] == [POST]            # the denied hop was never requested
    assert fetch.chain[-1]["url"] == "https://jobs.example.com/search?q=data" and fetch.chain[-1]["denied"]


def test_more_than_five_redirects_is_not_checked():
    hops = {f"https://careers.datadoghq.com/r{i}": redirect(f"/r{i + 1}") for i in range(6)}
    res, fetch, t = status_of({POST: redirect("/r0"), **hops})
    assert res["result"] == "not_checked" and res["reason_code"] == "TOO_MANY_REDIRECTS"
    assert len(t.calls) == 6                             # the first request + 5 followed redirects


def test_budget_exhausted_before_a_hop_is_not_checked():
    def deny(url):
        raise BudgetExceeded("max_requests_per_board reached")
    fetch = fetch_url(POST, CFG, transport=FakeTransport({}), on_request=deny)
    assert checks.url_status(fetch, MARKERS)["reason_code"] == "BUDGET_EXCEEDED"


# --- url_status, each case of REVIEW follow-up 3 ------------------------------------------------
def test_open_200_same_path_no_marker():
    assert status_of({POST: page()})[0]["result"] == "open"


@pytest.mark.parametrize("code", [404, 410])
def test_closed_by_404_or_410(code):
    res = status_of({POST: page(status=code)})[0]
    assert res["result"] == "closed" and res["closed_by"] == f"status {code}"


def test_closed_by_redirect_to_search_page():
    res = status_of({POST: redirect("/search?q=data+engineer"),
                     "https://careers.datadoghq.com/search?q=data+engineer": page("<h1>Search jobs</h1>")})[0]
    assert res["result"] == "closed" and res["closed_by"] == "final path differs from requested path"
    assert res["final_url"].endswith("/search?q=data+engineer")


def test_closed_by_marker_phrase_with_span():
    res = status_of({POST: page("<h1>Data Engineer</h1><p>This job is no longer available.</p>")})[0]
    assert res["result"] == "closed" and res["closed_by"] == "marker 'no longer available'"
    assert res["spans"][0]["quote"] == "no longer available"


@pytest.mark.parametrize("code", [403, 429, 500, 503])
def test_other_status_is_not_checked_with_reason(code):
    res = status_of({POST: page(status=code)})[0]
    assert res["result"] == "not_checked" and res["reason_code"] == f"HTTP_{code}"


def test_403_after_redirect_is_not_checked_not_closed():
    res = status_of({POST: redirect("/login"), "https://careers.datadoghq.com/login": page(status=403)})[0]
    assert res["result"] == "not_checked" and res["reason_code"] == "HTTP_403"


def test_timeout_is_not_checked_and_never_retried():
    res, _, t = status_of({POST: TransportError("TIMEOUT", "read timed out")})
    assert res["result"] == "not_checked" and res["reason_code"] == "TIMEOUT_EXHAUSTED"
    assert len(t.calls) == 1


# --- derived status ----------------------------------------------------------------------------
@pytest.mark.parametrize("listing,url", [("listed", "closed"), ("unlisted", "open")])
def test_disputed(listing, url):
    assert derive_status(listing, url) == "disputed"


def test_liveness_listing():
    body = json.dumps({"jobs": [{"id": 1}, {"id": 2}], "meta": {"total": 2}}).encode()
    assert checks.liveness_listing(["1", "3"], body) == {"1": "listed", "3": "unlisted"}


# --- new_check ---------------------------------------------------------------------------------
def test_new_check_looks_at_every_earlier_version(tmp_path):
    store = VersionedStore(tmp_path / "memory" / "seen_postings.json", tmp_path / "rej.jsonl")
    store.write(0, {"postings": {"a": {}}}, "w")
    store.write(1, {"postings": {"b": {}}}, "w")          # "a" dropped from v2 but seen in v1
    assert checks.new_check("a", store.versions_dir, 2)["result"] == "seen"
    assert checks.new_check("b", store.versions_dir, 2) == {"result": "seen", "first_version": 2,
                                                            "versions_compared": 2}
    assert checks.new_check("c", store.versions_dir, 2)["result"] == "new"


# --- fixtures for content checks -------------------------------------------------------------------
def posting(description="", location="New York, New York, USA", pid="1"):
    return Posting("greenhouse", "datadog", pid, "Data Engineer", location, description)


PAY = "The reasonably estimated yearly salary for this role is: $59,000—$79,000 USD"


def test_sponsorship_phrase_with_span_and_absence_record():
    hit = checks.sponsorship_check(posting("Note: we are unable to sponsor visas."))
    assert hit["result"] == "no_sponsorship" and hit["spans"][0]["quote"] == "unable to sponsor"
    none = checks.sponsorship_check(posting("Build pipelines."))
    assert none["result"] == "not_stated" and none["spans"] == []
    assert none["evidence"]["absence"] == {"field": "description_text", "length": 16,
                                           "phrase_list_version": "o12_v1", "matches": 0}
    para = checks.sponsorship_check(posting("Visa support is not offered for this role."))
    assert para["result"] == "Not checked"


def test_pay_stated_hourly_and_non_usd():
    ok = checks.pay_check(posting(PAY))
    assert ok["result"] == "pay_stated" and ok["spans"][0]["quote"] == "$59,000—$79,000 USD"
    assert (ok["evidence"]["min"], ok["evidence"]["max"], ok["evidence"]["currency"],
            ok["evidence"]["period"]) == (59000, 79000, "USD", "year")
    assert checks.pay_check(posting("Pay: $25 - $30 USD per hour"))["result"] == "Not checked"
    assert checks.pay_check(posting("Salary €50,000 - €60,000 EUR"))["result"] == "Not checked"
    assert checks.pay_check(posting("Founded 2010 - 2020"))["result"] == "not_stated"


# --- span_check ----------------------------------------------------------------------------------
def write_listing(tmp_path, jobs):
    path = tmp_path / "greenhouse_fixture_attempt1.body"
    path.write_bytes(json.dumps({"jobs": jobs, "meta": {"total": len(jobs)}}).encode())
    return path, checks.sha256_bytes(path.read_bytes())


def test_span_check_pass_offset_mismatch_and_sha_mismatch(tmp_path):
    path, sha = write_listing(tmp_path, [{"id": 7, "location": {"name": "Denver, Colorado, USA"},
                                          "content": "&lt;p&gt;We are unable to sponsor.&lt;/p&gt;"}])
    good = {"field": "description_text", "start": 7, "end": 24, "quote": "unable to sponsor"}
    assert checks.span_check(good, "7", path, sha)["result"] == "pass"
    shifted = {**good, "start": 8, "end": 25}
    bad = checks.span_check(shifted, "7", path, sha)
    assert bad["result"] == "fail" and "nable to sponsor." in bad["detail"]
    assert checks.span_check({"field": "location", "start": 0, "end": 6, "quote": "Denver"}, "7", path,
                             sha)["result"] == "pass"
    assert checks.span_check(good, "7", path, "0" * 64)["result"] == "fail"


# --- Watcher B precedence (follow-up 4) -------------------------------------------------------------
def test_b_reject_beats_cannot_tell():
    # B1 fails (London), B3 Not checked (EUR pay): reject, not cannot_tell
    r = watcher_b.evaluate(posting("Salary €50,000 - €60,000 EUR", location="London, United Kingdom"))
    assert r.decision == "reject"
    assert r.constraints_failed == ["B1_location"] and r.constraints_not_checked == ["B3_pay_range"]


def test_b_cannot_tell_when_nothing_fails_but_something_is_not_checked():
    r = watcher_b.evaluate(posting(PAY + " Visa questions go to HR."))
    assert r.decision == "cannot_tell" and r.constraints_not_checked == ["B2_no_sponsorship_phrase"]


def test_b_keep_when_all_pass():
    r = watcher_b.evaluate(posting(PAY))
    assert r.decision == "keep" and not r.constraints_failed and not r.constraints_not_checked
    assert "B2_no_sponsorship_phrase" in r.absence_evidence


def test_b_rubric_version_mismatch(tmp_path):
    (tmp_path / "rubric_B.md").write_text("# rubric\n\nVersion: v2\n")
    with pytest.raises(watcher_b.RubricMismatch):
        watcher_b.require_rubric(tmp_path / "rubric_B.md")


# --- summary_recount PASS and FAIL ------------------------------------------------------------------
def summary_fixture(tmp_path, numbers, extra=""):
    (tmp_path / "runs").mkdir()
    with open(tmp_path / "runs" / "a.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerows([["id", "decision"], ["1", "KEPT"], ["2", "REJECTED"], ["3", "REJECTED"]])
    with open(tmp_path / "runs" / "b.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerows([["id", "decision"], ["1", "reject"], ["2", "keep"], ["3", "cannot_tell"]])
    rows = [{"id": "1", "check": "pay", "result": "pay_stated"}, {"id": "2", "check": "pay", "result": "Not checked"},
            {"id": "1", "check": "span_check", "result": "pass"}]
    (tmp_path / "runs" / "c.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    (tmp_path / "runs" / "t.jsonl").write_text('{"event": "start"}\n{"event": "end"}\n')
    (tmp_path / "runs" / "d.json").write_text(json.dumps({"new": ["9"], "gone": ["3", "4"], "unchanged": []}))
    body = "\n".join(f"- `{k}`: {v}" for k, v in numbers)
    text = (f"{extra}# Summary\n\n## Sources\n\n- filter_A: runs/a.csv\n- rubric_B: runs/b.csv\n"
            f"- checks: runs/c.jsonl\n- trace: runs/t.jsonl\n- diff: runs/d.json\n\n## Numbers\n\n{body}\n")
    path = tmp_path / "runs" / "summary.md"
    path.write_text(text)
    return path


REAL = [("watcher_a.KEPT", 1), ("watcher_a.CANNOT_TELL", 0), ("watcher_b.keep", 1), ("kept_by_a_or_b", 2),
        ("checks.pay.Not_checked", 1), ("checks.span_check.fail", 0), ("checks.rows", 3),
        ("trace.events", 2), ("diff.gone", 2), ("diff.new", 1)]


def test_summary_recount_pass(tmp_path):
    passed, lines = checks.summary_recount(summary_fixture(tmp_path, REAL), tmp_path)
    assert passed, lines
    assert lines[-1] == "RESULT: PASS (10 numbers checked, 0 problems)"


def test_summary_recount_fail_names_field_and_both_values(tmp_path):
    planted = [(k, 3 if k == "diff.gone" else v) for k, v in REAL]
    path = summary_fixture(tmp_path, planted,
                           extra="PLANTED ERROR: constructed to test summary_recount; diff.gone changed from 2 to 3\n")
    passed, lines = checks.summary_recount(path, tmp_path)
    assert not passed
    [mismatch] = [x for x in lines if x.startswith("MISMATCH")]
    assert "`diff.gone`: claim value 3 vs recomputed value 2" in mismatch


def test_summary_recount_fails_on_number_outside_numbers_section_and_unknown_key(tmp_path):
    path = summary_fixture(tmp_path, REAL + [("made.up", 5)], extra="We kept 4 postings.\n")
    passed, lines = checks.summary_recount(path, tmp_path)
    assert not passed
    assert any(x.startswith("UNCHECKED line 1") for x in lines)
    assert any("`made.up`: claim value 5 vs recomputed value (none" in x for x in lines)
