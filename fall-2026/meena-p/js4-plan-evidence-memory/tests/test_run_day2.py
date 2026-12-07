"""Offline tests for scripts/run_day2.py. No network: every test passes a fake transport, and the
workspace is a small copy under pytest's tmp_path built from 12 real day-1 postings. The real
memory/, notes/ and runs/ are only read. Fake responses are constructed here; they are not
Greenhouse or careers.datadoghq.com output."""

import hashlib
import importlib.util
import json
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src import checks, memory  # noqa: E402
from src.fetch import Response, TransportError  # noqa: E402
from src.store import VersionedStore  # noqa: E402

BODY = "greenhouse_datadog_attempt1.body"
LISTING = "https://boards-api.greenhouse.io/v1/boards/datadog/jobs?content=true"
DATE = "Sun, 06 Dec 2026 12:00:00 GMT"
RUN_ID = "20261206T120000Z"


def load_script(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


run_day2 = load_script("run_day2")
REAL = sorted(json.loads((ROOT / "data" / "day1" / BODY).read_bytes())["jobs"], key=lambda j: int(j["id"]))
DAY1 = REAL[:12]
GONE = DAY1[:7]                       # listed on day 1, absent on day 2: 7 available, 6 sampled
BOTH = DAY1[7:]                       # 5 on both days: 3 sampled as controls
NEW = REAL[12:14]                     # absent on day 1, listed on day 2
DAY2 = BOTH + NEW


def listing_body(jobs, total=None):
    return json.dumps({"jobs": jobs, "meta": {"total": len(jobs) if total is None else total}}).encode()


@pytest.fixture
def ws(tmp_path):
    """A workspace with config/, rubric_B.md, the recount script, a 12-posting day 1 and memory v1."""
    root = tmp_path / "ws"
    shutil.copytree(ROOT / "config", root / "config")
    shutil.copyfile(ROOT / "rubric_B.md", root / "rubric_B.md")
    (root / "scripts").mkdir()
    shutil.copyfile(ROOT / "scripts" / "recount_day2.py", root / "scripts" / "recount_day2.py")
    d1 = root / "data" / "day1"
    d1.mkdir(parents=True)
    body = listing_body(DAY1)
    (d1 / BODY).write_bytes(body)
    src = json.loads((ROOT / "data" / "day1" / "SOURCE.json").read_text())
    src.update(response_sha256=hashlib.sha256(body).hexdigest(), bytes=len(body), ledger_job_count=len(DAY1))
    (d1 / "SOURCE.json").write_text(json.dumps(src))
    state = memory.build_day1_state(memory.greenhouse_ids(body), src, f"data/day1/{BODY}")
    VersionedStore(root / "memory" / "seen_postings.json", root / "runs" / "rej.jsonl").write(0, state, "test seed")
    return root


class FakeTransport:
    """url -> Response, or an exception to raise, or a list consumed one per call."""

    def __init__(self, routes):
        self.routes, self.calls = routes, []

    def get(self, url, timeout):
        self.calls.append((url, timeout))
        r = self.routes.get(url)
        if isinstance(r, list):
            r = r.pop(0)
        if r is None:
            r = Response(200, b"<html><body>Apply now</body></html>", {"Date": DATE})
        if isinstance(r, Exception):
            raise r
        return r


def page(text, status=200, **headers):
    return Response(status, f"<html><body>{text}</body></html>".encode(), {"Date": DATE, **headers})


def default_routes():
    g = [j["absolute_url"] for j in GONE]
    return {
        LISTING: Response(200, listing_body(DAY2), {"Date": DATE}),
        g[0]: Response(404, b"", {"Date": DATE}),
        g[1]: page("This job is no longer available."),                                   # marker -> closed
        g[2]: Response(301, b"", {"Date": DATE, "Location": "https://careers.datadoghq.com/"}),   # path changed
        g[3]: page("Senior Engineer. Apply now."),                                        # open -> disputed
        g[4]: Response(403, b"", {"Date": DATE}),                                         # not_checked HTTP_403
        g[5]: Response(302, b"", {"Date": DATE, "Location": "https://example.com/x"}),    # off the allow-list
    }


def run(ws, transport, gate="allowed", lines=None, **kw):
    lines = [] if lines is None else lines
    clock = iter(range(10_000))
    return run_day2.run(root=ws, gate=gate, transport=transport, monotonic=lambda: next(clock) * 0.01,
                        sleep=kw.pop("sleep", lambda s: None), out=lines.append, run_id=RUN_ID, **kw)


def rows(ws, check):
    path = ws / "runs" / RUN_ID / "checks.jsonl"
    return [r for r in map(json.loads, path.read_text().splitlines()) if r["check"] == check]


# --- the whole run --------------------------------------------------------------------------------
def test_full_run_offline(ws):
    t, lines = FakeTransport(default_routes()), []
    assert run(ws, t, lines=lines) == 0, "\n".join(lines)
    rd = ws / "runs" / RUN_ID

    # step 2: listing saved under raw/, recorded, verified
    (f,) = [json.loads(x) for x in (rd / "fetch.jsonl").read_text().splitlines()]
    assert f["used"] and f["http_status"] == 200 and f["date_header"] == DATE and f["jobs"] == len(DAY2)
    assert f["sha256"] == hashlib.sha256((rd / "raw" / BODY).read_bytes()).hexdigest()

    # step 5a: sample = first 6 gone + first 3 controls, by numeric id; one GET each (+1 hop for the 301s)
    url_rows = {r["id"]: r for r in rows(ws, "liveness_url")}
    assert list(url_rows) == [str(j["id"]) for j in GONE[:6] + BOTH[:3]]
    got = {str(j["id"]): url_rows[str(j["id"])] for j in GONE[:6]}
    g = [str(j["id"]) for j in GONE]
    assert [got[i]["result"] for i in g[:6]] == ["closed", "closed", "closed", "open", "not_checked", "not_checked"]
    assert got[g[4]]["reason_code"] == "HTTP_403" and got[g[5]]["reason_code"] == "POLICY_DENIED"
    assert not any("example.com" in u for u, _ in t.calls)          # the denied hop was never sent
    assert [url_rows[str(j["id"])]["result"] for j in BOTH[:3]] == ["open", "open", "not_checked"]
    assert str(GONE[6]["id"]) not in url_rows                         # never backfilled past 6

    # derived status: the open-but-unlisted id is disputed
    derived = {r["id"]: r["result"] for r in rows(ws, "derived_status")}
    assert derived[g[3]] == "disputed" and derived[g[0]] == "gone" and derived[g[6]] == "gone"

    # step 6: memory v2 by CAS, every fact sourced as fetched with this run
    v, state = VersionedStore(ws / "memory" / "seen_postings.json").read()
    assert v == 2 and set(state["postings"]) == {str(j["id"]) for j in DAY1 + NEW}
    for p in state["postings"].values():
        for k in ("listing_status", "url_status", "status"):
            assert p[k]["source"]["kind"] == "fetched" and p[k]["source"]["run_id"] == RUN_ID
    assert state["postings"][g[6]]["url_status"]["reason_code"] == "NOT_IN_URL_SAMPLE"
    assert state["postings"][g[0]]["first_seen"]["value"] == "2026-11-10T20:39:24+00:00"   # kept from v1

    # steps 7A/7B: notes written by two processes, sourced as fetched
    nv, notes_state = VersionedStore(ws / "notes" / "notes.json").read()
    assert nv == 2 and {r["source"]["kind"] for r in notes_state["records"]} == {"fetched"}

    # step 8 and fresh-is-not-true
    diff = json.loads((rd / "diff.json").read_text())
    assert (len(diff["new"]), len(diff["gone"]), len(diff["unchanged"])) == (2, 7, 5)
    first = (ws / "runs" / "D_diff_day1_day2.md").read_text().splitlines()[0]
    assert first == ("Nov 10 JS2 capture, seeded into JS4 (v1, ledger 2026-11-10T20:39:24+00:00) vs Dec 6 live "
                     f"fetch (v2, request time {f['request_time_utc']}, Date header {DATE})")
    fresh = (ws / "runs" / "D_fresh_not_true.md").read_text()
    assert f"**{g[3]}: DISPUTED, unlisted but URL open**" in fresh

    # steps 9-10: both recounts pass
    assert (rd / "recount.txt").read_text().splitlines()[-1] == "RECOUNT: PASS"
    ok, report = checks.summary_recount(rd / "SUMMARY.md", ws)
    assert ok, "\n".join(report)

    # every hop counts: 1 listing + 6 gone (one 301 adds a hop) + 2 controls = 10; the third control
    # is refused by the budget (see the next test)
    assert len(t.calls) == 10


def test_budget_caps_requests_and_reports_budget_exceeded(ws):
    t = FakeTransport(default_routes())
    assert run(ws, t) == 0
    assert len(t.calls) == 10                                          # max_requests_per_board
    last = rows(ws, "liveness_url")[-1]
    assert last["result"] == "not_checked" and last["reason_code"] == "BUDGET_EXCEEDED"
    reqs = [json.loads(x) for x in (ws / "runs" / RUN_ID / "trace.jsonl").read_text().splitlines()]
    assert sum(e["event"] == "request" for e in reqs) == 10


def test_listing_429_waits_retry_after_retries_once_and_drops_a_control(ws):
    routes = {LISTING: [Response(429, b"slow down", {"Retry-After": "7"}),
                        Response(200, listing_body(DAY2), {"Date": DATE})]}
    slept, t = [], FakeTransport(routes)
    assert run(ws, t, gate="disallowed", sleep=slept.append) == 0
    assert slept == [7]
    fetches = [json.loads(x) for x in (ws / "runs" / RUN_ID / "fetch.jsonl").read_text().splitlines()]
    assert [(f["attempt"], f["http_status"], f["used"]) for f in fetches] == [(1, 429, False), (2, 200, True)]
    assert (ws / "runs" / RUN_ID / "raw_rejected" / BODY).exists()
    trace = (ws / "runs" / RUN_ID / "trace.jsonl").read_text()
    assert '"change": "waited 7 s per Retry-After"' in trace
    assert [r["sample_role"] for r in rows(ws, "liveness_url")].count("control") == 2


@pytest.mark.parametrize("retry_after", [None, "31", "abc"])
def test_listing_429_without_a_usable_retry_after_stops_without_retry(ws, retry_after):
    headers = {"Retry-After": retry_after} if retry_after else {}
    t = FakeTransport({LISTING: Response(429, b"", headers)})
    lines = []
    assert run(ws, t, lines=lines) == 1
    assert len(t.calls) == 1 and any(x.startswith("STOP RATE_LIMITED_EXHAUSTED") for x in lines)
    assert VersionedStore(ws / "memory" / "seen_postings.json").version() == 1


@pytest.mark.parametrize("failure, code", [(TransportError("TIMEOUT", "t"), "TIMEOUT_EXHAUSTED"),
                                           (Response(500, b"", {}), "UPSTREAM_5XX_ERROR"),
                                           (Response(404, b"", {}), "BOARD_NOT_FOUND"),
                                           (Response(200, listing_body(DAY2, total=99), {}), "CHECK_FAILED")])
def test_listing_failure_stops_with_no_memory_v2_and_no_retry(ws, failure, code):
    t, lines = FakeTransport({LISTING: failure}), []
    assert run(ws, t, lines=lines) == 1
    assert len(t.calls) == 1 and any(x.startswith(f"STOP {code}") for x in lines)
    assert not (ws / "memory" / "versions" / "v2.json").exists()
    assert not (ws / "notes").exists()


def test_gate_disallowed_makes_no_url_gets(ws):
    t = FakeTransport(default_routes())
    assert run(ws, t, gate="disallowed") == 0
    assert [u for u, _ in t.calls] == [LISTING]
    url_rows = rows(ws, "liveness_url")
    assert len(url_rows) == 9
    assert {(r["result"], r["reason_code"]) for r in url_rows} == {("not_checked", "GATE_DISALLOWED")}
    ok, report = checks.summary_recount(ws / "runs" / RUN_ID / "SUMMARY.md", ws)
    assert ok, "\n".join(report)


def test_refuses_without_an_explicit_gate_or_into_an_existing_run_dir(ws):
    t, lines = FakeTransport({}), []
    assert run(ws, t, gate=None, lines=lines) == 1 and lines[-1].startswith("REFUSED")
    (ws / "runs" / RUN_ID).mkdir(parents=True)
    assert run(ws, t, lines=lines) == 1 and lines[-1].startswith("REFUSED")
    assert t.calls == []


def test_a_host_off_the_allow_list_is_refused_by_policy_before_sending(ws):
    class Inner:
        calls = []

        def get(self, url, timeout):
            self.calls.append(url)
            return Response(200, b"", {})

    from src.policy import PolicyViolation, SecurityPolicy
    guarded = run_day2.GuardedTransport(SecurityPolicy(ws), Inner())
    with pytest.raises(PolicyViolation):
        guarded.get("https://example.com/jobs", 5)
    with pytest.raises(PolicyViolation):
        guarded.get("http://boards-api.greenhouse.io/v1/boards/datadog/jobs", 5)
    assert Inner.calls == []


def test_gone_ids_are_fetched_before_controls_so_the_budget_drops_controls_first(ws):
    t = FakeTransport(default_routes())
    assert run(ws, t) == 0
    by_url = {j["absolute_url"]: ("gone" if j in GONE else "control") for j in GONE + BOTH}
    order = [by_url[u] for u, _ in t.calls if u in by_url]
    assert order == sorted(order, key=lambda k: k != "gone")             # every gone GET precedes every control
    summary = (ws / "runs" / RUN_ID / "SUMMARY.md").read_text()
    assert "Field changes come from the two raw listing files" in summary
    assert "new, gone and unchanged counts come from memory v1 and v2" in summary
