"""Offline tests for scripts/controlled_failure.py (prompts/03_fixes.md item 3). No network:
every URL check goes to FakeTransport.

Inputs per test, under tmp_path:
- data/js4_day2/v2.json and the Dec 6 body: SEEDED copies of this folder's seeded JS4 data;
- runs/CONSTRUCTED_tonight_listing.body: a CONSTRUCTED "tonight" listing = the Dec 6 jobs minus
  GONE (+ the two escalating ids), so those ids are gone tonight.
"""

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

_spec = importlib.util.spec_from_file_location("controlled_failure", ROOT / "scripts" / "controlled_failure.py")
cf = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cf)

ESCALATING = ["8242795", "8328266"]    # sponsorship wording outside O12 (the gate would ESCALATE first)
GONE = ["8394802", "8414181"]          # larger ids than ESCALATING, so ESCALATING are met (and passed over) first
CONTROLS = ["1497543", "1694375"]      # the two smallest ids memory v2 records as listed
TONIGHT = "runs/CONSTRUCTED_tonight_listing.body"


class FakeTransport:
    def __init__(self, closed=(), redirect_all=False):
        self.closed, self.redirect_all, self.calls = set(closed), redirect_all, []

    def get(self, url, timeout):
        self.calls.append(url)
        pid = url.split("/detail/")[1].split("/")[0]
        if self.redirect_all and "hop" not in url:
            return Response(302, b"", {"Location": url + "&hop=1"})
        if pid in self.closed:
            return Response(404, b"<html>CONSTRUCTED 404 page</html>", {"Date": "CONSTRUCTED"})
        return Response(200, b"<html>CONSTRUCTED open posting page</html>", {"Date": "CONSTRUCTED"})


@pytest.fixture
def root(tmp_path):
    for rel in ("config/run.json", "config/markers_v1.json", cf.MEMORY, cf.MEMORY_BODY):
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / rel, tmp_path / rel)
    data = json.loads((ROOT / cf.MEMORY_BODY).read_bytes())
    drop = set(GONE + ESCALATING)
    jobs = [j for j in data["jobs"] if str(j["id"]) not in drop]
    tonight = {"CONSTRUCTED": "tonight's listing for tests: the Dec 6 jobs minus some ids",
               "jobs": jobs, "meta": {"total": len(jobs)}}
    (tmp_path / "runs").mkdir()
    (tmp_path / TONIGHT).write_bytes(json.dumps(tonight).encode())
    return tmp_path


def run(root, transport=None, live=True, fetched=None):
    lines = []
    fetched = fetched or datetime.now(timezone.utc) - timedelta(hours=1)
    code = cf.main(["--listing", TONIGHT, "--listing-fetched-at", fetched.isoformat(), "--run-id",
                    "20261213T230000Z", *(["--live"] if live else [])], root=root, transport=transport,
                   out=lines.append)
    return code, "\n".join(lines)


def batches(root):
    d = root / cf.OUT_DIR
    return (json.loads((d / "SEEDED_trigger_batch.json").read_text()),
            json.loads((d / "SEEDED_recovery_batch.json").read_text()))


def test_selection_picks_two_gone_and_two_controls_and_passes_over_escalating_ids(root):
    t = FakeTransport()
    code, text = run(root, t)
    assert code == 0
    trigger, _ = batches(root)
    assert list(trigger)[0] == "label" and trigger["label"] == "SEEDED_trigger"
    assert [p["id"] for p in trigger["postings"]] == sorted(CONTROLS + GONE)
    assert {trigger["evidence"][i]["role"] for i in GONE} == {"gone"}
    for pid in ESCALATING:
        assert f"passed over: {pid} (gone): sponsorship wording outside O12" in text
    assert len(t.calls) == 4


def test_closed_id_is_refused_by_the_url_check_not_stale_data(root):
    code, text = run(root, FakeTransport(closed=GONE))
    assert code == 0
    trigger, recovery = batches(root)
    r = gate.check(trigger, datetime.now(timezone.utc), root)
    assert (r.outcome, r.reason_code) == (gate.REFUSED, "URL_CLOSED")
    assert sorted(c["id"] for c in r.evidence["closed"]) == GONE
    assert {c["final_status"] for c in r.evidence["closed"]} == {404}
    assert "verdict: REFUSED URL_CLOSED; produced by: URL check" in text
    assert "STALE_DATA" not in text.split("## Gate")[1].split("recovery")[0]
    saved = json.loads((root / cf.OUT_DIR / f"{GONE[0]}.json").read_text())
    assert saved["final_status"] == 404 and (root / cf.OUT_DIR / f"{GONE[0]}.body").exists()
    assert (root / cf.OUT_TXT).read_text().startswith("# F_controlled_failure")


def test_recovery_drops_closed_ids_and_has_a_different_fingerprint(root):
    _, text = run(root, FakeTransport(closed=GONE))
    trigger, recovery = batches(root)
    assert [p["id"] for p in recovery["postings"]] == CONTROLS
    assert recovery["label"] == "SEEDED_recovery"
    assert gate.batch_fingerprint(recovery) != gate.batch_fingerprint(trigger)
    assert "fingerprints differ: True" in text
    r = gate.check(recovery, datetime.now(timezone.utc), root)
    assert r.reason_code not in cf.URL_REASONS
    assert (r.outcome, r.reason_code) == (gate.REFUSED, "NO_APPROVAL")    # nothing approved by the script
    assert not (root / gate.APPROVALS_FILE).exists()


def test_all_open_gives_no_url_reason(root):
    _, text = run(root, FakeTransport())
    trigger, recovery = batches(root)
    r = gate.check(trigger, datetime.now(timezone.utc), root)
    assert r.reason_code not in cf.URL_REASONS and r.reason_code != "STALE_DATA"
    assert (r.outcome, r.reason_code) == (gate.REFUSED, "NO_APPROVAL")
    assert gate.batch_fingerprint(recovery) == gate.batch_fingerprint(trigger)


def test_dry_run_sends_nothing_and_writes_nothing(root):
    t = FakeTransport()
    code, text = run(root, t, live=False)
    assert code == 0 and t.calls == []
    assert not (root / cf.OUT_DIR).exists() and not (root / cf.OUT_TXT).exists()
    assert "verdict: DEFERRED URL_NOT_CHECKED; produced by: URL check" in text


def test_stale_tonight_listing_is_refused_before_any_request(root):
    t = FakeTransport()
    code, text = run(root, t, fetched=datetime.now(timezone.utc) - timedelta(hours=25))
    assert code == 1 and "STALE_DATA" in text and t.calls == []


def test_never_more_than_four_requests_even_with_redirects(root):
    t = FakeTransport(redirect_all=True)
    code, text = run(root, t)
    assert code == 0 and len(t.calls) == 4
    _, recovery = batches(root)
    statuses = [json.loads((root / cf.OUT_DIR / f"{i}.json").read_text())["reason_code"] for i in CONTROLS + GONE]
    assert statuses.count("BUDGET_EXCEEDED") == 2


def test_recorded_run_is_never_overwritten(root):
    assert run(root, FakeTransport())[0] == 0
    before = (root / cf.OUT_TXT).read_bytes()
    code, text = run(root, FakeTransport(closed=GONE))
    assert code == 1 and "never overwritten" in text
    assert (root / cf.OUT_TXT).read_bytes() == before
