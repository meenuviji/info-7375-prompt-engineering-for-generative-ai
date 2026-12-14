"""The live run: tonight's listing, both watchers, URL checks, proposal, gate before approval.
(prompts/04_live_tools.md, BUILD 1.) Meena runs it; Claude Code never does.

  .venv/bin/python scripts/live_run.py

- Refuses to start if runs/live_latest.json exists (one live run per night; nothing overwritten).
- run_id = UTC start time, YYYYMMDDTHHMMSSZ. Everything goes under runs/L_<run_id>/.
- Network, all through src/policy.py's SecurityPolicy (GET, HTTPS, port 443, allow-listed host) and
  one request budget from config/run.json (max_requests_per_board, max_total_requests,
  max_wall_clock_seconds, request_timeout_seconds capped at the seconds left):
  1 GET of https://boards-api.greenhouse.io/v1/boards/datadog/jobs?content=true (no retry, no
    redirect followed); then
  URL checks through src/fetch_url.py, ONLY for postings kept by both watchers, at most 10
    (APPROVAL.md section 6), sorted by id; every hop counts against the budget. None kept: no
    URL request is sent.
- The proposal is built with src/proposal.build_proposal, as scripts/run_eval.py does (Watcher A,
  Watcher B, url_status open), and written with proposal.write_batches to runs/L_<run_id>/batches/
  (an empty proposal still gets batch_1.json).
- Every batch is gated with no approval ("gate before approval"): the expected verdict for a
  non-empty fresh batch is REFUSED NO_APPROVAL; for an empty one REFUSED EMPTY_PROPOSAL.
- Writes runs/L_<run_id>/LIVE_RUN.txt, then runs/live_latest.json, and prints the next command.
Every file: temp file in the same folder, then os.replace (src/proposal.atomic_write), never over
an existing file.
"""

import json
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src import checks, gate, proposal, runconfig  # noqa: E402
from src.fetch import TransportError  # noqa: E402
from src.fetch_url import BudgetExceeded, fetch_url  # noqa: E402
from src.fingerprint import id_sort_key  # noqa: E402
from src.memory import greenhouse_ids  # noqa: E402
from src.policy import PolicyViolation, SecurityPolicy  # noqa: E402

LISTING_URL = "https://boards-api.greenhouse.io/v1/boards/{board}/jobs?content=true"
LATEST = Path("runs/live_latest.json")
MAX_URL_CHECKS = proposal.ATTENTION_BUDGET          # APPROVAL.md section 6: 10


class Stop(Exception):
    pass


def utc_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="microseconds")


def header(headers, name):
    return next((v for k, v in (headers or {}).items() if k.lower() == name.lower()), None)


class Budget:
    """config/run.json limits for this run; one board, so every request counts against it."""

    def __init__(self, cfg, monotonic=time.monotonic):
        self.cfg, self.monotonic = cfg, monotonic
        self.start = monotonic()
        self.per_host = Counter()

    @property
    def used(self) -> int:
        return sum(self.per_host.values())

    def remaining(self) -> float:
        return self.cfg.max_wall_clock_seconds - (self.monotonic() - self.start)

    def timeout(self) -> float:
        return max(0.001, min(self.cfg.request_timeout_seconds, self.remaining()))

    def on_request(self, url: str) -> None:
        if self.used >= self.cfg.max_requests_per_board:
            raise BudgetExceeded(f"max_requests_per_board {self.cfg.max_requests_per_board} reached")
        if self.used >= self.cfg.max_total_requests:
            raise BudgetExceeded(f"max_total_requests {self.cfg.max_total_requests} reached")
        if self.remaining() <= 0:
            raise BudgetExceeded(f"max_wall_clock_seconds {self.cfg.max_wall_clock_seconds} reached")
        self.per_host[urlsplit(url).hostname] += 1


class GuardedTransport:
    """src/policy.py is asked before every request; only then does the inner transport send."""

    def __init__(self, policy: SecurityPolicy, inner):
        self.policy, self.inner = policy, inner

    def get(self, url, timeout):
        self.policy.validate_network_request("GET", url)
        return self.inner.get(url, timeout)


def write_text(path: Path, text: str) -> None:
    proposal.atomic_write(path, text.encode("utf-8"))


def main(argv=None, root: Path = ROOT, transport=None, out=print, run_id: str | None = None) -> int:
    root = Path(root)
    if (root / LATEST).exists():
        out(f"REFUSED: {LATEST} exists; a live run was already recorded. Nothing sent, nothing written.")
        return 1
    run_id = run_id or datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    run_rel = Path("runs") / f"L_{run_id}"
    if (root / run_rel).exists():
        out(f"REFUSED: {run_rel} exists. Nothing sent, nothing written.")
        return 1
    cfg = runconfig.load(root / "config" / "run.json")
    policy = SecurityPolicy(root)
    if transport is None:
        from src.fetch import RequestsTransport
        transport = RequestsTransport()
    net = GuardedTransport(policy, transport)
    budget = Budget(cfg)
    written, lines = [], [f"# LIVE_RUN {run_id} (prompts/04_live_tools.md): listing, watchers, URL checks, "
                          "proposal, gate before approval"]
    latest = None
    try:
        latest = _run(root, run_id, run_rel, cfg, net, budget, written, lines)
    except Stop as e:
        lines += ["", f"STOP: {e}", "No proposal was built; runs/live_latest.json was not written."]
    lines += ["", f"requests per host: {dict(budget.per_host)} (total {budget.used}; budget "
              f"{cfg.max_requests_per_board} per board, {cfg.max_total_requests} total)"]
    write_text(root / run_rel / "LIVE_RUN.txt", "\n".join(lines) + "\n")
    written.insert(0, str(run_rel / "LIVE_RUN.txt"))
    if latest is not None:
        write_text(root / LATEST, json.dumps(latest, indent=2) + "\n")
        written.append(str(LATEST))
    code = 0 if latest is not None else 1
    for line in lines:
        out(line)
    out("")
    out("written:")
    for w in written:
        out(f"  {w}")
    if latest is not None:
        out("")
        out("next (the controlled failure; Meena runs it):")
        out(f"  .venv/bin/python scripts/controlled_failure.py --live --listing {latest['listing_path']} "
            f"--listing-fetched-at {latest['listing_fetched_at']} --run-id {latest['run_id']}")
    return code


def _run(root, run_id, run_rel, cfg, net, budget, written, lines) -> dict:
    # 1. the listing: one GET, no retry
    url = LISTING_URL.format(board=cfg.board)
    try:
        budget.on_request(url)
    except BudgetExceeded as e:
        raise Stop(f"BUDGET_EXCEEDED before the listing: {e}")
    fetched_at = utc_iso()
    try:
        resp = net.get(url, budget.timeout())
    except PolicyViolation as e:
        raise Stop(f"POLICY_DENIED: {e}")
    except TransportError as e:
        raise Stop(f"{e.kind}: {e.detail} (no retry)")
    date = header(resp.headers, "Date")
    fetch_rec = {"url": url, "http_status": resp.status, "request_time_utc": fetched_at, "date_header": date,
                 "bytes": len(resp.body), "sha256": proposal.sha256(resp.body)}
    lines += [f"listing GET {url}", f"  request time (UTC): {fetched_at}", f"  HTTP Date header: {date}",
              f"  status {resp.status}, {len(resp.body)} bytes, sha256 {fetch_rec['sha256']}"]
    raw_rel = run_rel / "raw" / ("greenhouse_datadog_attempt1.body" if resp.status == 200
                                 else "rejected_greenhouse_datadog_attempt1.body")
    proposal.atomic_write(root / raw_rel, resp.body)
    written.append(str(raw_rel))
    write_text(root / run_rel / "fetch.json", json.dumps(fetch_rec, indent=2) + "\n")
    written.append(str(run_rel / "fetch.json"))
    if resp.status != 200:
        raise Stop(f"listing status {resp.status} (no retry)")
    try:
        ids = greenhouse_ids(resp.body)
    except (ValueError, KeyError, TypeError) as e:
        raise Stop(f"CHECK_FAILED: listing structure: {e!r}")
    lines.append(f"  listing total: {len(ids)} postings (meta.total == len(jobs))")

    # 2. watchers (no URL results yet), then URL checks for postings kept by both, at most 10
    first = proposal.build_proposal(resp.body, {}, run_id=run_id, listing_fetched_at=fetched_at,
                                    listing_body_path=str(raw_rel), board=cfg.board)
    cand = first["candidates"]
    kept = sorted((c["id"] for c in cand if c["watcher_a"] == "KEPT" and c["watcher_b"] == "keep"), key=id_sort_key)
    to_check = kept[:MAX_URL_CHECKS]
    jobs = {str(j["id"]): j for j in json.loads(resp.body)["jobs"]}
    markers = checks.load_markers(root / "config" / "markers_v1.json")
    url_checks = {}
    for pid in to_check:
        f = fetch_url(jobs[pid].get("absolute_url") or "", cfg, transport=net, timeout=budget.timeout(),
                      on_request=budget.on_request)
        rec = {"id": pid, "check": "liveness_url", **checks.url_status(f, markers)}
        if f.body is not None:
            body_rel = run_rel / "url_bodies" / f"{pid}.body"
            proposal.atomic_write(root / body_rel, f.body)
            written.append(str(body_rel))
            rec["body_file"], rec["body_sha256"] = str(body_rel), proposal.sha256(f.body)
        url_checks[pid] = rec
    if url_checks:
        write_text(root / run_rel / "url_checks.jsonl",
                   "".join(json.dumps(r, sort_keys=True) + "\n" for r in url_checks.values()))
        written.append(str(run_rel / "url_checks.jsonl"))

    # 3. the proposal with the URL results, batches, gate before approval
    p = proposal.build_proposal(resp.body, url_checks, run_id=run_id, listing_fetched_at=fetched_at,
                                listing_body_path=str(raw_rel), board=cfg.board)
    cand = p["candidates"]
    paths = proposal.write_batches(p, root / run_rel / "batches")
    written += [str(x.relative_to(root)) for x in paths]
    titles = {c["id"]: c["title"] for c in cand}
    lines += ["", f"Watcher A: {dict(Counter(c['watcher_a'] for c in cand))}",
              f"Watcher B: {dict(Counter(c['watcher_b'] for c in cand))}",
              f"kept by both watchers: {len(kept)} ({', '.join(kept) or 'none'})",
              f"URL checks sent for: {len(to_check)} ({'none: nothing kept by both, no URL request sent' if not kept else ', '.join(to_check)})"]
    if len(kept) > len(to_check):
        lines.append(f"  not URL-checked (over the {MAX_URL_CHECKS}-posting attention budget): "
                     + ", ".join(kept[len(to_check):]))
    for pid, r in url_checks.items():
        lines.append(f"  {pid}: {r['result']} (final status {r.get('final_status')}, "
                     f"{r.get('closed_by') or r.get('reason_code') or 'ok'}; final URL {r.get('final_url')})")
    lines += ["", f"proposed: {len(p['proposed_ids'])}"]
    for pid in p["proposed_ids"]:
        lines.append(f"  {pid}: {titles[pid]}")
    now = datetime.now(timezone.utc)
    lines += ["", f"## Gate before approval (no approval recorded for this run), gate time {now.isoformat()}"]
    verdicts = []
    for b, path in zip(p["batches"], paths):
        r = gate.check(b, now, root)
        verdicts.append(r)
        lines += [f"batch {b['batch_index']} of {b['batch_count']} ({len(b['postings'])} postings, "
                  f"{path.relative_to(root)}): fingerprint {b['fingerprint_at_build']}",
                  f"  verdict: {r.outcome} {r.reason_code}",
                  "  evidence: " + json.dumps(r.evidence, sort_keys=True, ensure_ascii=False)]
    if not p["proposed_ids"]:
        lines.append("THE PROPOSAL IS EMPTY: no posting was kept by both watchers with an open URL check; "
                     f"the gate said {verdicts[0].outcome} {verdicts[0].reason_code}.")
    skipped = sum(not c["proposed"] for c in cand)
    lines += ["", f"tonight's skip rate = skipped / evaluated = {skipped} / {len(cand)} = {skipped / len(cand):.4f}",
              f"  split: listed {len(cand)}; kept by both watchers {len(kept)}; URL-checked {len(to_check)}; "
              f"proposed {len(p['proposed_ids'])}"]

    return {"run_id": run_id, "listing_path": str(raw_rel), "listing_fetched_at": fetched_at}


if __name__ == "__main__":
    sys.exit(main())
