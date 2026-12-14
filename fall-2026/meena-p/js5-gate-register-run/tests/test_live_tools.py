"""Offline tests for scripts/live_run.py and scripts/fingerprint_change.py (prompts/04_live_tools.md).

No network: live_run gets a FakeTransport whose listing is a CONSTRUCTED Greenhouse body (TEST-ONLY
postings made up here). Every test works in its own tmp folder with copies of config/ (and, for
fingerprint_change, eval/CONSTRUCTED_control.json). The approval in the fingerprint test is
written by scripts/approve.py's main() into the tmp folder, labelled CONSTRUCTED test approver.
"""

import html
import importlib.util
import json
import shutil
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src import gate  # noqa: E402
from src.fetch import Response  # noqa: E402


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


live_run, fingerprint_change, approve = load("live_run"), load("fingerprint_change"), load("approve")

GOOD = ("<p>Write SQL and Python and build dashboards in Tableau.</p>"
        "<p>The annual base salary range for this role is $80,000 - $100,000 USD.</p>")


def job(i, keep=True):
    return {"id": 2000000 + i, "title": "Junior Data Analyst" if keep else "Senior Account Executive",
            "location": {"name": "Austin, Texas, USA"}, "content": html.escape(GOOD),
            "absolute_url": f"https://careers.datadoghq.com/detail/{2000000 + i}/?gh_jid={2000000 + i}"}


class FakeTransport:
    """CONSTRUCTED responses only. The listing body is CONSTRUCTED; posting pages say open."""

    def __init__(self, jobs, redirect_pages=False):
        self.body = json.dumps({"CONSTRUCTED": "test listing", "jobs": jobs, "meta": {"total": len(jobs)}}).encode()
        self.redirect_pages, self.calls = redirect_pages, []

    def get(self, url, timeout):
        self.calls.append(url)
        if url.startswith("https://boards-api.greenhouse.io/"):
            return Response(200, self.body, {"Date": "CONSTRUCTED Date header"})
        if self.redirect_pages and "hop=" not in url:
            return Response(302, b"", {"Location": url + "&hop=1"})
        return Response(200, b"<html>CONSTRUCTED open page</html>", {"Date": "CONSTRUCTED"})


@pytest.fixture
def root(tmp_path):
    (tmp_path / "config").mkdir()
    for f in ("run.json", "markers_v1.json"):
        shutil.copy(ROOT / "config" / f, tmp_path / "config" / f)
    (tmp_path / "eval").mkdir()
    shutil.copy(ROOT / "eval" / "CONSTRUCTED_control.json", tmp_path / "eval" / "CONSTRUCTED_control.json")
    (tmp_path / "runs").mkdir()
    return tmp_path


def run_live(root, transport, run_id="20261213T230000Z"):
    lines = []
    code = live_run.main([], root=root, transport=transport, out=lines.append, run_id=run_id)
    return code, "\n".join(lines)


# --- live_run ----------------------------------------------------------------------------------------
def test_nothing_kept_sends_exactly_one_request_and_records_empty_proposal(root):
    t = FakeTransport([job(i, keep=False) for i in range(5)])
    code, text = run_live(root, t)
    assert code == 0 and len(t.calls) == 1 and t.calls[0].endswith("/boards/datadog/jobs?content=true")
    run_dir = root / "runs" / "L_20261213T230000Z"
    report = (run_dir / "LIVE_RUN.txt").read_text()
    assert "verdict: REFUSED EMPTY_PROPOSAL" in report
    assert "THE PROPOSAL IS EMPTY" in report and "no URL request sent" in report
    assert "skip rate = skipped / evaluated = 5 / 5" in report
    assert (run_dir / "batches" / "batch_1.json").exists()
    assert (run_dir / "raw" / "greenhouse_datadog_attempt1.body").read_bytes() == t.body
    latest = json.loads((root / "runs" / "live_latest.json").read_text())
    assert latest == {"run_id": "20261213T230000Z",
                      "listing_path": "runs/L_20261213T230000Z/raw/greenhouse_datadog_attempt1.body",
                      "listing_fetched_at": latest["listing_fetched_at"]}
    assert (f"scripts/controlled_failure.py --live --listing {latest['listing_path']} --listing-fetched-at "
            f"{latest['listing_fetched_at']} --run-id 20261213T230000Z") in text


def test_url_checks_only_kept_postings_at_most_ten_and_gate_before_approval(root):
    t = FakeTransport([job(i) for i in range(12)] + [job(50, keep=False)])
    code, _ = run_live(root, t)
    assert code == 0 and len(t.calls) == 1 + 10
    assert not any("2000050" in u for u in t.calls)                      # not kept: never URL-checked
    report = (root / "runs" / "L_20261213T230000Z" / "LIVE_RUN.txt").read_text()
    assert "kept by both watchers: 12" in report and "over the 10-posting attention budget" in report
    assert "proposed: 10" in report and "verdict: REFUSED NO_APPROVAL" in report
    assert not (root / gate.APPROVALS_FILE).exists()


def test_live_run_never_sends_more_than_the_budget(root):
    budget = json.loads((root / "config" / "run.json").read_text())["max_requests_per_board"]
    t = FakeTransport([job(i) for i in range(12)], redirect_pages=True)   # every page costs 2 requests
    code, text = run_live(root, t)
    assert code == 0 and len(t.calls) == budget
    assert "BUDGET_EXCEEDED" in (root / "runs" / "L_20261213T230000Z" / "url_checks.jsonl").read_text()


def test_live_run_refuses_when_live_latest_exists(root):
    (root / "runs" / "live_latest.json").write_text("{}")
    t = FakeTransport([job(0)])
    code, text = run_live(root, t)
    assert code == 1 and t.calls == [] and "REFUSED" in text
    assert (root / "runs" / "live_latest.json").read_text() == "{}"
    assert not (root / "runs" / "L_20261213T230000Z").exists()


def test_live_run_refuses_an_existing_run_folder(root):
    (root / "runs" / "L_20261213T230000Z").mkdir()
    (root / "runs" / "L_20261213T230000Z" / "LIVE_RUN.txt").write_text("earlier")
    t = FakeTransport([job(0)])
    code, _ = run_live(root, t)
    assert code == 1 and t.calls == []
    assert (root / "runs" / "L_20261213T230000Z" / "LIVE_RUN.txt").read_text() == "earlier"


# --- fingerprint_change --------------------------------------------------------------------------------
def fc(root, *args, now):
    lines = []
    code = fingerprint_change.main(list(args), root=root, now=now, out=lines.append)
    return code, "\n".join(lines)


def test_build_approve_check_gives_approved_then_fingerprint_mismatch(root):
    now = datetime.now(timezone.utc)
    code, text = fc(root, "--build", now=now)
    assert code == 0
    batch_rel = fingerprint_change.BATCH
    batch = json.loads((root / batch_rel).read_text())
    fp = gate.batch_fingerprint(batch)
    cmd = fingerprint_change.approve_command(batch_rel, fp)
    assert cmd in text and "--approver 'Meena Periasamy'" in cmd
    # the approval Meena would type, written here by approve.py's main() into the tmp folder (TEST ONLY)
    args = ["--approver", gate.APPROVER, "--batch-file", str(batch_rel), "--fingerprint", fp]
    assert approve.main(args, root=root, now=now + timedelta(minutes=1), out=lambda *a: None) == 0
    code, text = fc(root, "--check", now=now + timedelta(minutes=2))
    assert code == 0
    report = (root / fingerprint_change.OUT_TXT).read_text()
    assert report.startswith("# G_fingerprint_change_CONSTRUCTED: CONSTRUCTED")
    assert "verdict: APPROVED APPROVAL_VALID" in report
    assert "verdict with the SAME approval: REFUSED FINGERPRINT_MISMATCH" in report
    assert "location: 'Austin, Texas, USA' -> 'London, United Kingdom'" in report
    changed = json.loads((root / fingerprint_change.CHANGED).read_text())
    assert changed["fingerprint_at_build"] == gate.batch_fingerprint(changed) != fp
    assert "NOT APPROVED" not in report


def test_check_without_approval_records_the_actual_verdict(root):
    now = datetime.now(timezone.utc)
    assert fc(root, "--build", now=now)[0] == 0
    code, _ = fc(root, "--check", now=now + timedelta(minutes=2))
    report = (root / fingerprint_change.OUT_TXT).read_text()
    assert code == 0 and "verdict: REFUSED NO_APPROVAL" in report and "NOT APPROVED" in report


def test_fingerprint_change_never_overwrites(root):
    now = datetime.now(timezone.utc)
    assert fc(root, "--build", now=now)[0] == 0
    before = (root / fingerprint_change.BATCH).read_bytes()
    code, text = fc(root, "--build", now=now + timedelta(minutes=5))
    assert code == 1 and "REFUSED" in text
    assert (root / fingerprint_change.BATCH).read_bytes() == before
    assert fc(root, "--check", now=now)[0] == 0
    report = (root / fingerprint_change.OUT_TXT).read_bytes()
    code, text = fc(root, "--check", now=now)
    assert code == 1 and "REFUSED" in text
    assert (root / fingerprint_change.OUT_TXT).read_bytes() == report
