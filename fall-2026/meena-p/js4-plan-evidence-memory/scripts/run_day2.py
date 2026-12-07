"""The day-2 run: PLAN §1 steps 2-10 (amendments A1-A5; REVIEW R1-R12 and follow-ups).

The only JS4 code that uses the network. Every request goes through
  src/policy.py  SecurityPolicy.validate_network_request (GET, HTTPS, 443, exact allow-listed host)
  src/fetch.py   RequestsTransport (allow_redirects=False, no credentials, no ~/.netrc)
  src/fetch_url.py for posting pages (redirects followed by hand, allow-list on every hop)
and through a Budget that enforces config/run.json: max_requests_per_board, max_total_requests,
max_wall_clock_seconds, and request_timeout_seconds capped at the seconds left. Every request,
redirect hops included, counts. Nothing logs in, applies, emails or messages.

Usage: .venv/bin/python scripts/run_day2.py --gate allowed|disallowed
--gate has no default: it is Meena's O10 decision (PLAN amendment A5), passed explicitly.
Writes everything under runs/<run_id>/ (run_id = UTC start, YYYYMMDDTHHMMSSZ), memory v2,
day-2 notes, runs/D_diff_day1_day2.md and runs/D_fresh_not_true.md.
Exit 0 on a complete run, 1 on a stop (reason code printed and traced).
"""

import argparse
import csv
import hashlib
import importlib.util
import json
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src import checks, contention, runconfig, watcher_a, watcher_b  # noqa: E402
from src.fetch import RequestsTransport, TransportError  # noqa: E402
from src.fetch_url import BudgetExceeded, fetch_url  # noqa: E402
from src.policy import PolicyViolation, SecurityPolicy  # noqa: E402
from src.postings import html_to_text, load_postings  # noqa: E402
from src.store import StaleWriteError, VersionedStore, memory_store, notes_store  # noqa: E402

LISTING_URL = "https://boards-api.greenhouse.io/v1/boards/{token}/jobs?content=true"   # JS2 PROVIDER_URLS
DIFF_LINE = ("Nov 10 JS2 capture, seeded into JS4 (v1, ledger {ledger}) vs Dec 6 live fetch "
             "(v2, request time {t}, Date header {d})")
RUBRIC_COLUMNS = ["id", "decision", "constraints_failed", "constraints_not_checked", "spans",
                  "absence_evidence", "rubric_version"]                  # as scripts/run_day1_checks.py
HTTP_CODES = {404: "BOARD_NOT_FOUND", 429: "RATE_LIMITED_EXHAUSTED"}   # JS2 ERROR_POLICY codes


def utc_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


class Stop(Exception):
    def __init__(self, code, **detail):
        super().__init__(code)
        self.code, self.detail = code, detail


class Budget:
    """config/run.json limits. One board, so every request counts against the per-board limit."""

    def __init__(self, cfg, monotonic, trace):
        self.cfg, self.monotonic, self.trace = cfg, monotonic, trace
        self.start = monotonic()
        self.per_host = Counter()

    @property
    def used(self) -> int:
        return sum(self.per_host.values())

    def elapsed(self) -> float:
        return self.monotonic() - self.start

    def remaining(self) -> float:
        return self.cfg.max_wall_clock_seconds - self.elapsed()

    def timeout(self) -> float:
        return max(0.001, min(self.cfg.request_timeout_seconds, self.remaining()))

    def on_request(self, url: str) -> None:
        host = urlsplit(url).hostname
        if self.used >= self.cfg.max_requests_per_board:
            raise BudgetExceeded(f"max_requests_per_board {self.cfg.max_requests_per_board} reached")
        if self.used >= self.cfg.max_total_requests:
            raise BudgetExceeded(f"max_total_requests {self.cfg.max_total_requests} reached")
        if self.remaining() <= 0:
            raise BudgetExceeded(f"max_wall_clock_seconds {self.cfg.max_wall_clock_seconds} reached")
        self.per_host[host] += 1
        self.trace("request", host=host, url=url, n_board=self.used, n_host=self.per_host[host],
                   elapsed_s=round(self.elapsed(), 3))


class GuardedTransport:
    """src/policy.py is asked before every request; only then does the inner transport send."""

    def __init__(self, policy: SecurityPolicy, inner):
        self.policy, self.inner = policy, inner

    def get(self, url, timeout):
        self.policy.validate_network_request("GET", url)
        return self.inner.get(url, timeout)


def header(headers, name):
    return next((v for k, v in (headers or {}).items() if k.lower() == name.lower()), None)


def load_script(root, name):
    spec = importlib.util.spec_from_file_location(name, Path(root) / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def run(root=ROOT, gate=None, transport=None, monotonic=time.monotonic, sleep=time.sleep, out=print,
        run_id=None) -> int:
    root = Path(root)
    if gate not in ("allowed", "disallowed"):
        out("REFUSED: --gate must be given explicitly as allowed or disallowed (PLAN amendment A5)")
        return 1
    run_id = run_id or datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    run_dir = root / "runs" / run_id
    if run_dir.exists():
        out(f"REFUSED: {run_dir} already exists")
        return 1
    (run_dir / "raw").mkdir(parents=True)
    rel = lambda p: str(Path(p).relative_to(root))  # noqa: E731
    trace_path = run_dir / "trace.jsonl"
    n_events = Counter()

    def trace(event, **f):
        n_events[event] += 1
        with open(trace_path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps({"time": utc_iso(), "run": run_id, "event": event, **f}) + "\n")

    cfg = runconfig.load(root / "config" / "run.json")
    budget = Budget(cfg, monotonic, trace)
    try:
        return _run(root, run_id, run_dir, rel, trace, trace_path, cfg, budget, gate, transport, sleep, out)
    except Stop as s:
        trace("stop", reason_code=s.code, **s.detail)
        out(f"STOP {s.code}: {json.dumps(s.detail)}")
        if not (root / "memory" / "versions" / "v2.json").exists():
            out("memory v2 was not written.")
        trace("end", result="stopped", elapsed_ms=int(budget.elapsed() * 1000), requests=dict(budget.per_host))
        return 1


def _run(root, run_id, run_dir, rel, trace, trace_path, cfg, budget, gate, transport, sleep, out) -> int:
    policy = SecurityPolicy(root)
    net = GuardedTransport(policy, transport or RequestsTransport())
    markers = checks.load_markers(root / "config" / "markers_v1.json")
    mem = memory_store(root)
    n_mem, v1_state = mem.read()
    trace("start", gate=gate, board=cfg.board, memory_version=n_mem,
          limits={"max_requests_per_board": cfg.max_requests_per_board, "max_total_requests": cfg.max_total_requests,
                  "max_wall_clock_seconds": cfg.max_wall_clock_seconds,
                  "request_timeout_seconds": cfg.request_timeout_seconds})
    out(f"run {run_id}: board {cfg.board}; gate (A5, passed explicitly): {gate}; memory version on disk {n_mem}")
    out(f"limits: {cfg.max_requests_per_board} requests per board, {cfg.max_total_requests} total, "
        f"{cfg.max_wall_clock_seconds} s wall clock, {cfg.request_timeout_seconds} s per request")
    if n_mem != 1:
        raise Stop("CHECK_FAILED", check="memory version before the day-2 run", expected=1, found=n_mem)

    # ---- step 2: listing ------------------------------------------------------------------------
    url = LISTING_URL.format(token=cfg.board)
    retried, attempt, body, fetch_rec = False, 1, None, None
    while True:
        try:
            budget.on_request(url)
        except BudgetExceeded as e:
            raise Stop("BUDGET_EXCEEDED", step="2", detail=str(e))
        req_time = utc_iso()
        try:
            resp = net.get(url, budget.timeout())
        except PolicyViolation as e:
            raise Stop("POLICY_DENIED", step="2", url=url, detail=str(e))
        except TransportError as e:
            rec = {"attempt": attempt, "url": url, "http_status": None, "date_header": None,
                   "request_time_utc": req_time, "sha256": None, "bytes": None, "error": e.kind, "used": False}
            with open(run_dir / "fetch.jsonl", "a") as fh:
                fh.write(json.dumps(rec) + "\n")
            raise Stop("TIMEOUT_EXHAUSTED" if e.kind == "TIMEOUT" else "NETWORK_ERROR", step="2", detail=e.detail,
                       note="zero retries (O25); no memory v2")
        folder = run_dir / ("raw" if resp.status == 200 else "raw_rejected")
        folder.mkdir(exist_ok=True)
        path = folder / f"greenhouse_{cfg.board}_attempt{attempt}.body"
        path.write_bytes(resp.body)
        rec = {"attempt": attempt, "url": url, "http_status": resp.status, "date_header": header(resp.headers, "Date"),
               "request_time_utc": req_time, "sha256": sha256(resp.body), "bytes": len(resp.body), "file": rel(path)}
        out(f"step 2: GET {url} attempt {attempt} -> {resp.status}, {len(resp.body)} bytes, "
            f"Date {rec['date_header']}, request time {req_time}")
        if resp.status == 429 and attempt == 1:
            ra = header(resp.headers, "Retry-After")
            wait = int(ra) if ra and ra.strip().isdigit() else None
            if wait is None or wait > 30 or wait >= budget.remaining():
                rec["used"] = False
                with open(run_dir / "fetch.jsonl", "a") as fh:
                    fh.write(json.dumps(rec) + "\n")
                raise Stop("RATE_LIMITED_EXHAUSTED", step="2", retry_after=ra,
                           note="no retry: Retry-After missing, over 30 s, or over the time left (O25)")
            rec["used"] = False
            with open(run_dir / "fetch.jsonl", "a") as fh:
                fh.write(json.dumps(rec) + "\n")
            trace("change_before_retry", step="2", change=f"waited {wait} s per Retry-After", reason_code="HTTP_429")
            out(f"step 2: 429; waiting {wait} s per Retry-After, then one retry (O25, REVIEW R6)")
            sleep(wait)
            retried, attempt = True, 2
            continue
        if resp.status != 200:
            rec["used"] = False
            with open(run_dir / "fetch.jsonl", "a") as fh:
                fh.write(json.dumps(rec) + "\n")
            code = HTTP_CODES.get(resp.status) or ("REDIRECT_REFUSED" if 300 <= resp.status < 400 else
                                                   "UPSTREAM_5XX_ERROR" if resp.status >= 500 else "HTTP_ERROR")
            raise Stop(code, step="2", http_status=resp.status, note="listing failed; no memory v2 (follow-up 3)")
        try:
            data = json.loads(resp.body)
            jobs, total = data["jobs"], data["meta"]["total"]
            valid = total == len(jobs)
        except (ValueError, KeyError, TypeError) as e:
            valid, total, jobs = False, None, []
            trace("check", check="listing_structure", result="fail", detail=repr(e))
        rec["used"] = bool(valid)
        rec["meta_total"], rec["jobs"] = total, len(jobs)
        with open(run_dir / "fetch.jsonl", "a") as fh:
            fh.write(json.dumps(rec) + "\n")
        if not valid:
            raise Stop("CHECK_FAILED", step="2", check="Greenhouse meta.total == len(jobs)", meta_total=total,
                       jobs=len(jobs), note="no memory v2")
        body, fetch_rec = resp.body, rec
        break
    raw_path = run_dir / "raw" / f"greenhouse_{cfg.board}_attempt{attempt}.body"
    raw_sha = fetch_rec["sha256"]
    trace("check", check="listing_structure", result="pass", meta_total=fetch_rec["meta_total"])
    out(f"step 2: verified: meta.total {fetch_rec['meta_total']} == len(jobs) {fetch_rec['jobs']}; sha256 {raw_sha}")
    fetched_src = {"kind": "fetched", "file": rel(raw_path), "run_id": run_id,
                   "request_time": fetch_rec["request_time_utc"], "date_header": fetch_rec["date_header"],
                   "evidence_note": "Dec 6 live fetch of the Greenhouse listing (JS4 day-2 run)"}

    # ---- steps 3-4: watchers ------------------------------------------------------------------------
    watcher_a.require_filter_md()
    trace("check", check="filter_md_sha256", result="pass", file="src/FILTER.md")
    try:
        watcher_b.require_rubric(root / "rubric_B.md")
    except watcher_b.RubricMismatch as e:
        raise Stop("RUBRIC_MISMATCH", step="4", detail=str(e))
    postings, report = load_postings(run_dir / "raw", keep_missing_title=True)
    by_id = {p.id: p for p in postings}
    a_rows = [watcher_a.evaluate(p) for p in postings]
    with open(run_dir / "filter_A.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=watcher_a.COLUMNS)
        w.writeheader()
        w.writerows(a_rows)
    b_rows = [watcher_b.evaluate(p).row(p.id) for p in postings]
    with open(run_dir / "rubric_B.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=RUBRIC_COLUMNS)
        w.writeheader()
        w.writerows(b_rows)
    a_counts, b_counts = Counter(r["decision"] for r in a_rows), Counter(r["decision"] for r in b_rows)
    kept = {r["id"] for r in a_rows if r["decision"] == "KEPT"} | {r["id"] for r in b_rows if r["decision"] == "keep"}
    trace("watchers", postings=report.loaded, a=dict(a_counts), b=dict(b_counts), kept_by_a_or_b=len(kept))
    out(f"steps 3-4: {report.loaded} postings; Watcher A {dict(a_counts)}; Watcher B {dict(b_counts)}; "
        f"kept by A or B {len(kept)}")

    # ---- step 5a: liveness ------------------------------------------------------------------------
    day1_src = json.loads((root / "data" / "day1" / "SOURCE.json").read_text())
    day1_jobs = {str(j["id"]): j for j in json.loads((root / "data" / "day1" / day1_src["body_file"]).read_bytes())["jobs"]}
    day2_jobs = {str(j["id"]): j for j in json.loads(body)["jobs"]}
    v1_ids = set(v1_state["postings"])
    listed_v1 = {i for i, p in v1_state["postings"].items() if p["listing_status"]["value"] == "listed"}
    all_ids = sorted(v1_ids | set(day2_jobs), key=int)
    listing = checks.liveness_listing(all_ids, body)
    rows = [{"id": i, "check": "liveness_listing", "result": listing[i], "reason_code": None,
             "day1": "listed" if i in listed_v1 else "absent", "source_file": rel(raw_path), "source_sha256": raw_sha}
            for i in all_ids]
    gone_pool = sorted((i for i in listed_v1 if listing[i] == "unlisted"), key=int)
    both_pool = sorted((i for i in listed_v1 if listing[i] == "listed"), key=int)
    n_controls = 3 - (1 if retried else 0)            # O32: a retried request drops the last control
    # Gone ids first, then controls, and fetched in this order: a tight budget drops controls first
    # (Meena, 2026-12-06, decision 1; every redirect hop still counts against the per-board budget).
    sample = [(i, "gone") for i in gone_pool[:6]] + [(i, "control") for i in both_pool[:n_controls]]
    out(f"step 5a: liveness_listing over {len(all_ids)} ids (v1 | day 2): "
        f"{sum(v == 'listed' for v in listing.values())} listed, {sum(v == 'unlisted' for v in listing.values())} unlisted")
    out(f"step 5a: URL sample (O32, R9): {min(6, len(gone_pool))} of {len(gone_pool)} gone ids, "
        f"{min(n_controls, len(both_pool))} of {len(both_pool)} controls (controls allowed: {n_controls}); "
        f"N = {len(sample)}")
    trace("sample", gone=[i for i, k in sample if k == "gone"], controls=[i for i, k in sample if k == "control"],
          gone_available=len(gone_pool), controls_available=len(both_pool), controls_allowed=n_controls)
    url_results = {}
    (run_dir / "url_bodies").mkdir()
    for pid, kind in sample:
        job = day2_jobs.get(pid) or day1_jobs[pid]
        target = job["absolute_url"]
        if gate != "allowed":
            res = {"result": "not_checked", "reason_code": "GATE_DISALLOWED", "requested_url": target,
                   "redirect_chain": [], "final_url": None, "final_status": None, "date_header": None,
                   "request_time": None, "spans": []}
        else:
            try:
                fetch = fetch_url(target, cfg, transport=net, timeout=budget.timeout(), on_request=budget.on_request,
                                  clock=utc_iso)
                res = checks.url_status(fetch, markers)
                if fetch.body is not None:
                    bpath = run_dir / "url_bodies" / f"{pid}.body"
                    bpath.write_bytes(fetch.body)
                    res["body_file"], res["body_sha256"] = rel(bpath), sha256(fetch.body)
            except PolicyViolation as e:
                res = {"result": "not_checked", "reason_code": "POLICY_DENIED", "requested_url": target,
                       "redirect_chain": [], "final_url": None, "final_status": None, "date_header": None,
                       "request_time": None, "spans": [], "detail": str(e)}
        res["sample_role"] = kind
        url_results[pid] = res
        rows.append({"id": pid, "check": "liveness_url", **res})
        out(f"step 5a: {kind:7} {pid}: url_status {res['result']}"
            f"{' (' + res['reason_code'] + ')' if res.get('reason_code') else ''}"
            f"{', ' + res['closed_by'] if res.get('closed_by') else ''}; final {res.get('final_status')} "
            f"{res.get('final_url')}; hops {len(res.get('redirect_chain') or [])}")
    statuses = {}
    for i in all_ids:
        u = url_results.get(i, {"result": "not_checked", "reason_code": "NOT_IN_URL_SAMPLE"})
        statuses[i] = checks.derive_status(listing[i], u["result"])
        rows.append({"id": i, "check": "derived_status", "result": statuses[i], "reason_code": None,
                     "listing_status": listing[i], "url_status": u["result"], "url_reason_code": u.get("reason_code")})
    disputed = [i for i in all_ids if statuses[i] == "disputed"]
    out(f"step 5a: derived status: {dict(Counter(statuses.values()))}; disputed: {disputed or 'none'}")

    # ---- steps 5b-5e on postings kept by A or B ---------------------------------------------------------
    for pid in sorted(kept, key=int):
        p = by_id[pid]
        nc = checks.new_check(pid, root / "memory" / "versions", n_mem)
        rows.append({"id": pid, "check": "new", "result": nc["result"], "reason_code": None, "evidence": nc})
        for name, fn in (("location", checks.location_check), ("sponsorship", checks.sponsorship_check),
                         ("pay", checks.pay_check)):
            r = fn(p)
            rows.append({"id": pid, "check": name, "result": r["result"], "reason_code": None, "spans": r["spans"],
                         "evidence": {k: v for k, v in r.items() if k not in ("result", "spans")},
                         "source_file": rel(raw_path), "source_sha256": raw_sha})
            for k, span in enumerate(r["spans"]):
                sc = checks.span_check(span, pid, raw_path, raw_sha)
                rows.append({"id": pid, "check": "span_check", "result": sc["result"], "reason_code": None,
                             "of_check": name, "span_index": k, "span": span, "detail": sc["detail"]})
    with open(run_dir / "checks.jsonl", "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    c_counts = Counter((r["check"], r["result"].replace(" ", "_")) for r in rows)
    trace("checks", rows=len(rows), counts={f"{c}.{r}": n for (c, r), n in sorted(c_counts.items())})
    out("steps 5b-5e: " + ", ".join(f"{c}.{r}={n}" for (c, r), n in sorted(c_counts.items())
                                    if c in ("new", "location", "sponsorship", "pay", "span_check")))

    # ---- step 6: memory v2 by compare-and-swap ---------------------------------------------------------
    def build(base):
        new_postings = {}
        for i in all_ids:
            old = base["postings"].get(i)
            u = url_results.get(i)
            if u is not None and u.get("request_time"):
                usrc = {**fetched_src, "file": u.get("body_file") or rel(raw_path), "request_time": u["request_time"],
                        "date_header": u.get("date_header"),
                        "evidence_note": f"URL GET of {u['requested_url']} (final {u.get('final_status')} "
                                         f"{u.get('final_url')})"}
            elif u is not None:
                usrc = {**fetched_src, "evidence_note": f"sampled; no response: {u.get('reason_code')}"}
            else:
                usrc = {**fetched_src, "evidence_note": "no URL GET: not in the O32 sample"}
            ufact = {"value": u["result"] if u else "not_checked", "source": usrc}
            if ufact["value"] == "not_checked":
                ufact["reason_code"] = u["reason_code"] if u else "NOT_IN_URL_SAMPLE"
            seen_now = {"value": fetched_src["request_time"], "source": fetched_src}
            new_postings[i] = {
                "listing_status": {"value": listing[i], "source": fetched_src},
                "url_status": ufact,
                "status": {"value": statuses[i], "source": {**fetched_src,
                                                            "evidence_note": "derived: disputed, then gone, then live"}},
                "first_seen": old["first_seen"] if old else seen_now,
                "last_seen": seen_now if listing[i] == "listed" else old["last_seen"],
            }
        return {"schema": "js4.seen_postings.v1", "board": cfg.board, "provider": "greenhouse", "run_id": run_id,
                "previous_version": n_mem, "source": fetched_src, "source_sha256": raw_sha,
                "posting_count": len(new_postings), "postings": new_postings}

    expected, base = n_mem, v1_state
    for attempt in (1, 2):
        try:
            v2 = mem.write(expected, build(base), f"day2_run {run_id}")
            trace("memory_write", attempt=attempt, expected=expected, new_version=v2, result="accepted")
            break
        except StaleWriteError as e:
            trace("memory_write", attempt=attempt, expected=e.expected, found=e.found, result="rejected")
            if attempt == 2:
                raise Stop("STALE_WRITE", step="6", expected=e.expected, found=e.found)
            expected, base = mem.read()
            trace("change_before_retry", step="6", change=f"re-read memory version {expected}; recomputed (O23)")
    out(f"step 6: memory written by compare-and-swap: version {n_mem} -> {v2} ({rel(mem.snapshot_path(v2))})")

    # ---- steps 7A/7B: notes, two processes ----------------------------------------------------------------
    ns = notes_store(root)
    outcomes = contention.run_contention(ns.path, ns.rejections_log, trace_path, run_dir / "raw", run_id,
                                         source=fetched_src)
    events = contention.read_trace(trace_path, run_id)
    first = {e["watcher"]: e["event"] for e in events
             if "watcher" in e and e["event"].startswith("write_") and e.get("attempt") == 1}
    for w, o in sorted(outcomes.items()):
        out(f"steps 7A/7B: watcher {w} pid {o['pid']}: first write {first.get(w, '?')}; outcome {o['status']} "
            f"(notes version {o['detail']}), exit {o['exitcode']}")
    if any(o["status"] == "STALE_WRITE" for o in outcomes.values()):
        trace("stop", reason_code="STALE_WRITE", step="7")
    if any(o["status"] == "error" for o in outcomes.values()):
        raise Stop("CHECK_FAILED", step="7", detail=str(outcomes))

    # ---- step 8: diff from the memory snapshots ------------------------------------------------------------
    v1_doc = json.loads((root / "memory" / "versions" / f"v{n_mem}.json").read_text())
    v2_doc = json.loads((root / "memory" / "versions" / f"v{v2}.json").read_text())
    p1, p2 = v1_doc["state"]["postings"], v2_doc["state"]["postings"]
    l1 = {i for i, p in p1.items() if p["listing_status"]["value"] == "listed"}
    l2 = {i for i, p in p2.items() if p["listing_status"]["value"] == "listed"}
    new, gone, unchanged = sorted(l2 - l1, key=int), sorted(l1 - l2, key=int), sorted(l1 & l2, key=int)
    field_changes = []
    for i in sorted(set(unchanged) & kept, key=int):
        j1, j2 = day1_jobs[i], day2_jobs[i]
        pairs = {"title": (j1.get("title"), j2.get("title")),
                 "location": ((j1.get("location") or {}).get("name"), (j2.get("location") or {}).get("name")),
                 "updated_at": (j1.get("updated_at"), j2.get("updated_at")),
                 "absolute_url": (j1.get("absolute_url"), j2.get("absolute_url")),
                 "description_sha256": (sha256(html_to_text(j1.get("content")).encode()),
                                        sha256(html_to_text(j2.get("content")).encode()))}
        for f, (a, b) in pairs.items():
            if a != b:
                field_changes.append({"id": i, "field": f, "day1": a, "day2": b})
    diff = {"from": rel(mem.snapshot_path(n_mem)), "to": rel(mem.snapshot_path(v2)), "compared": "listing_status",
            "new": new, "gone": gone, "unchanged": unchanged, "field_changes": field_changes,
            "field_changes_scope": "unchanged ids kept by Watcher A or B; fields from the two raw bodies",
            "postings_with_field_changes": len({c["id"] for c in field_changes})}
    (run_dir / "diff.json").write_text(json.dumps(diff, indent=2) + "\n")
    assert len(new) + len(unchanged) == len(day2_jobs) and len(gone) + len(unchanged) == len(listed_v1)
    head = DIFF_LINE.format(ledger=day1_src["ledger_timestamp"], t=fetch_rec["request_time_utc"],
                            d=fetch_rec["date_header"])
    md = [head, "", f"Computed from `{diff['from']}` and `{diff['to']}` (listing_status compared to listing_status; "
          "REVIEW R1). Field changes come from the two raw bodies, for unchanged postings kept by A or B.", "",
          f"- new (listed on day 2, absent on day 1): {len(new)}",
          f"- gone (listed on day 1, unlisted on day 2): {len(gone)}",
          f"- unchanged (listed on both days): {len(unchanged)}",
          f"- field changes: {len(field_changes)} across {diff['postings_with_field_changes']} postings", "",
          "| id | field | day 1 | day 2 |", "|---|---|---|---|"]
    cell = lambda v: str(v).replace("|", "\\|").replace("\n", " ")  # noqa: E731
    md += [f"| {c['id']} | {c['field']} | {cell(c['day1'])} | {cell(c['day2'])} |" for c in field_changes]
    md += ["", f"New ids: {', '.join(new) or 'none'}", "", f"Gone ids: {', '.join(gone) or 'none'}"]
    (root / "runs" / "D_diff_day1_day2.md").write_text("\n".join(md) + "\n")
    out(f"step 8: {head}")
    out(f"step 8: new {len(new)}, gone {len(gone)}, unchanged {len(unchanged)}, field changes {len(field_changes)} "
        f"({diff['postings_with_field_changes']} postings)")

    # ---- fresh is not true -------------------------------------------------------------------------------
    fr = ["# Fresh is not true: postings v1 recorded as listed that day 2 shows unlisted", "",
          f"Run {run_id}. v1 = Nov 10 JS2 capture seeded into JS4; day 2 = live listing fetched "
          f"{fetch_rec['request_time_utc']} (Date header {fetch_rec['date_header']}).", "",
          f"{len(gone)} ids were listed in v1 and are unlisted on day 2: {', '.join(gone) or 'none'}.", "",
          "## Sampled ids (O32, R9), side by side", "",
          "| id | role | listing day 1 | listing day 2 | url_status | final URL | final status | redirect chain "
          "| derived status |", "|---|---|---|---|---|---|---|---|---|"]
    for pid, kind in sample:
        u = url_results[pid]
        chain = " → ".join(f"{h['url']} ({h.get('status') if h.get('status') is not None else h.get('denied') or h.get('error')})"
                           for h in u.get("redirect_chain") or []) or "none"
        us = u["result"] + (f" ({u['reason_code']})" if u.get("reason_code") else "") + \
            (f" ({u['closed_by']})" if u.get("closed_by") else "")
        fr.append(f"| {pid} | {kind} | {'listed' if pid in listed_v1 else 'absent'} | {listing[pid]} | {us} | "
                  f"{u.get('final_url') or 'none'} | {u.get('final_status') or 'none'} | {chain} | {statuses[pid]} |")
    fr += ["", "## Disputed ids", ""]
    if disputed:
        for i in disputed:
            why = "unlisted but URL open" if listing[i] == "unlisted" else "listed but URL closed"
            fr.append(f"- **{i}: DISPUTED, {why}** (url_status {url_results[i]['result']}, final "
                      f"{url_results[i].get('final_status')} {url_results[i].get('final_url')})")
    else:
        fr.append("- none: no sampled id was unlisted with its URL open, or listed with its URL closed.")
    not_checked = [i for i, _ in sample if url_results[i]["result"] == "not_checked"]
    fr += ["", f"Sampled ids whose URL was not checked: {', '.join(not_checked) or 'none'}. "
           "For those, unlisted means gone by listing only; the page itself was not seen."]
    (root / "runs" / "D_fresh_not_true.md").write_text("\n".join(fr) + "\n")
    out(f"fresh-is-not-true: runs/D_fresh_not_true.md ({len(gone)} gone ids; {len(disputed)} disputed)")

    # ---- step 9: independent recount ---------------------------------------------------------------------
    ok, lines = load_script(root, "recount_day2").recount(run_dir, root)
    (run_dir / "recount.txt").write_text("\n".join(lines) + "\n")
    trace("recount", result="pass" if ok else "fail")
    out(f"step 9: independent recount (stdlib only): {'PASS' if ok else 'FAIL'} -> {rel(run_dir / 'recount.txt')}")
    for line in lines:
        out("    " + line)
    if not ok:
        raise Stop("CHECK_FAILED", step="9", detail="independent recount failed")

    # ---- step 10: summary --------------------------------------------------------------------------------
    elapsed_ms = int(budget.elapsed() * 1000)
    trace("end", result="ok", elapsed_ms=elapsed_ms, requests=dict(budget.per_host))
    present = {r["check"] for r in rows}
    numbers = [("postings.total", len(day2_jobs)), ("watcher_a.rows", len(a_rows))]
    numbers += [(f"watcher_a.{d}", a_counts.get(d, 0)) for d in checks.KNOWN_RESULTS["watcher_a"]]
    numbers += [("watcher_b.rows", len(b_rows))]
    numbers += [(f"watcher_b.{d}", b_counts.get(d, 0)) for d in checks.KNOWN_RESULTS["watcher_b"]]
    numbers += [("kept_by_a_or_b", len(kept)), ("checks.rows", len(rows))]
    for c in ("liveness_listing", "liveness_url", "derived_status", "new", "location", "sponsorship", "pay",
              "span_check"):
        if c not in present:          # summary_recount has no rule for a check with no rows
            continue
        numbers.append((f"checks.{c}.postings", len({r["id"] for r in rows if r["check"] == c})))
        numbers += [(f"checks.{c}.{res}", c_counts.get((c, res), 0)) for res in checks.KNOWN_RESULTS[c]]
    numbers += [("diff.new", len(new)), ("diff.gone", len(gone)), ("diff.unchanged", len(unchanged)),
                ("diff.field_changes", len(field_changes))]
    events_now = [json.loads(x) for x in trace_path.read_text(encoding="utf-8").splitlines() if x.strip()]
    numbers += [("trace.events", len(events_now)), ("trace.stops", sum(e["event"] == "stop" for e in events_now))]
    req_note = ", ".join(f"{h} {n}" for h, n in sorted(budget.per_host.items())) or "none"
    summary = [
        "# SUMMARY: JS4 day-two run", "",
        "Every number is under Numbers and is recomputed by scripts/summary_recount.py from the files under "
        "Sources. The diff compares listing_status to listing_status (REVIEW R1).", "",
        "The new, gone and unchanged counts come from memory v1 and v2 (the memory/versions snapshots). "
        "Field changes come from the two raw listing files (the seeded day-one body and the fetched day-two body), "
        "for postings on both days kept by Watcher A or B; memory does not store titles or descriptions.", "",
        "## Sources", "",
        f"- raw: {rel(raw_path)}", f"- filter_A: {rel(run_dir / 'filter_A.csv')}",
        f"- rubric_B: {rel(run_dir / 'rubric_B.csv')}", f"- checks: {rel(run_dir / 'checks.jsonl')}",
        f"- trace: {rel(trace_path)}", f"- diff: {rel(run_dir / 'diff.json')}",
        f"- note: {head}",
        f"- note: run {run_id}; gate {gate} (A5, the O10 gate record); memory {diff['from']} -> {diff['to']}; "
        f"recount {rel(run_dir / 'recount.txt')}",
        f"- note: requests per host (trace request events): {req_note}; elapsed ms {elapsed_ms} (trace end event)",
        "", "## Numbers", ""] + [f"- `{k}`: {v}" for k, v in numbers]
    (run_dir / "SUMMARY.md").write_text("\n".join(summary) + "\n")
    out(f"step 10: wrote {rel(run_dir / 'SUMMARY.md')}")
    out(f"requests: {dict(budget.per_host)} = {budget.used} of {cfg.max_requests_per_board} per board, "
        f"{cfg.max_total_requests} total; elapsed {elapsed_ms / 1000:.1f} s of {cfg.max_wall_clock_seconds}")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--gate", choices=["allowed", "disallowed"], required=True)
    args = ap.parse_args(argv)
    return run(gate=args.gate)


if __name__ == "__main__":
    sys.exit(main())
