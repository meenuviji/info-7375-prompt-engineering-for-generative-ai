"""Tests for PLAN step 1 (src/day1.py), the memory schema, run config and policy. Offline.

load_day1 runs only against a copy of data/day1/ under tmp_path; the real data/day1/ and
memory/ are only read, never written.
"""

import hashlib
import json
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src import memory, runconfig  # noqa: E402
from src.day1 import EXIT_OK, EXIT_STOPPED, load_day1  # noqa: E402
from src.policy import ALLOWED_HOSTS, PolicyViolation, SecurityPolicy  # noqa: E402
from src.store import memory_store  # noqa: E402

REAL_DAY1 = ROOT / "data" / "day1"
SOURCE = json.loads((REAL_DAY1 / "SOURCE.json").read_text())
BODY = REAL_DAY1 / SOURCE["body_file"]


@pytest.fixture
def root(tmp_path):
    shutil.copytree(REAL_DAY1, tmp_path / "data" / "day1")
    return tmp_path


def run(root):
    lines = []
    return load_day1(root, out=lines.append), lines


def trace(root):
    return [json.loads(x) for x in (root / "runs" / "day1_load" / "trace.jsonl").read_text().splitlines()]


def test_day1_copy_matches_source_json():
    assert hashlib.sha256(BODY.read_bytes()).hexdigest() == SOURCE["response_sha256"]
    assert SOURCE["request_time"] == "unknown" and SOURCE["date_header"] is None


def test_v1_id_count_equals_job_count_recounted_from_raw_body(root):
    code, _ = run(root)
    assert code == EXIT_OK
    version, state = memory_store(root).read()
    raw = json.loads(BODY.read_bytes())          # independent recount: plain json, no src code
    raw_ids = {str(j["id"]) for j in raw["jobs"]}
    assert version == 1
    assert set(state["postings"]) == raw_ids
    assert len(state["postings"]) == len(raw["jobs"]) == raw["meta"]["total"] == state["posting_count"]


def test_every_v1_fact_has_a_nonempty_seeded_js2_raw_source(root):
    run(root)
    _, state = memory_store(root).read()
    assert state["provenance"] == "seeded_js2_raw"
    assert state["source_sha256"] == SOURCE["response_sha256"]
    assert state["request_time"] == "unknown"
    facts = ("listing_status", "url_status", "status", "first_seen", "last_seen")
    for pid, posting in state["postings"].items():
        assert set(posting) == set(facts), pid
        for fact in facts:
            src = posting[fact]["source"]
            assert src and src["kind"] == "seeded_js2_raw", (pid, fact)
            assert src["run_id"] == SOURCE["run_id"]
            assert src["ledger_timestamp"] == SOURCE["ledger_timestamp"]
            assert src["date_header"] is None
            assert src["evidence_note"] == memory.DAY1_EVIDENCE_NOTE
        assert posting["listing_status"]["value"] == "listed"
        assert posting["url_status"]["value"] == "not_checked"
        assert posting["url_status"]["reason_code"] == "NO_URL_CHECK_ON_DAY1"
        assert posting["status"]["value"] == "live"
        assert posting["first_seen"]["value"] == posting["last_seen"]["value"] == SOURCE["ledger_timestamp"]


def test_second_run_stops_with_memory_exists_and_changes_nothing(root):
    assert run(root)[0] == EXIT_OK
    before = (root / "memory" / "seen_postings.json").read_bytes()
    code, lines = run(root)
    assert code == EXIT_STOPPED
    assert lines[-1].startswith("STOP MEMORY_EXISTS")
    assert (root / "memory" / "seen_postings.json").read_bytes() == before
    assert trace(root)[-1]["reason_code"] == "MEMORY_EXISTS"


def test_tampered_copy_stops_with_sha_mismatch_and_writes_no_memory(root):
    body = root / "data" / "day1" / SOURCE["body_file"]
    data = bytearray(body.read_bytes())
    data[-2] ^= 0x01                                  # flip one bit near the end
    body.write_bytes(bytes(data))
    code, lines = run(root)
    assert code == EXIT_STOPPED
    assert lines[-1].startswith("STOP SHA_MISMATCH")
    assert not (root / "memory" / "seen_postings.json").exists()
    assert trace(root)[-1]["reason_code"] == "SHA_MISMATCH"


def test_missing_body_stops_with_sha_mismatch(root):
    (root / "data" / "day1" / SOURCE["body_file"]).unlink()
    code, lines = run(root)
    assert code == EXIT_STOPPED and lines[-1].startswith("STOP SHA_MISMATCH")


@pytest.mark.parametrize("listing,url,expected", [
    ("unlisted", "open", "disputed"),     # first match: disputed beats gone
    ("listed", "closed", "disputed"),
    ("unlisted", "closed", "gone"),
    ("unlisted", "not_checked", "gone"),
    ("listed", "open", "live"),
    ("listed", "not_checked", "live"),
])
def test_derived_status_first_match_order(listing, url, expected):
    assert memory.derive_status(listing, url) == expected


def test_derived_status_rejects_unknown_values():
    with pytest.raises(ValueError):
        memory.derive_status("listed", "not_verified_live")   # retired (REVIEW follow-up 3)


def test_run_config_limits_and_allow_list():
    cfg = runconfig.load()
    assert (cfg.max_requests_per_board, cfg.max_total_requests, cfg.max_wall_clock_seconds,
            cfg.request_timeout_seconds) == (10, 20, 180, 10)
    assert cfg.allowed_hosts == ALLOWED_HOSTS == {"boards-api.greenhouse.io", "careers.datadoghq.com"}


def test_run_config_missing_limit_is_refused(tmp_path):
    data = json.loads(runconfig.RUN_CONFIG.read_text())
    del data["max_wall_clock_seconds"]
    (tmp_path / "run.json").write_text(json.dumps(data))
    with pytest.raises(runconfig.RunConfigError):
        runconfig.load(tmp_path / "run.json")


@pytest.mark.parametrize("url,ok", [
    ("https://boards-api.greenhouse.io/v1/boards/datadog/jobs?content=true", True),
    ("https://careers.datadoghq.com/detail/123/", True),
    ("https://boards.greenhouse.io/datadog/jobs/123", False),
    ("https://api.lever.co/v0/postings/palantir?mode=json", False),
    ("https://jobs.lever.co/palantir", False),
    ("http://careers.datadoghq.com/detail/123/", False),
    ("https://careers.datadoghq.com.evil.example/", False),
])
def test_policy_allows_exactly_the_plan_allow_list(url, ok):
    policy = SecurityPolicy(ROOT)
    if ok:
        policy.validate_network_request("GET", url)
    else:
        with pytest.raises(PolicyViolation):
            policy.validate_network_request("GET", url)


def test_policy_refuses_non_get():
    with pytest.raises(PolicyViolation):
        SecurityPolicy(ROOT).validate_network_request("POST", "https://careers.datadoghq.com/x")


def test_copied_filter_modules_import_and_run_v1():
    from src import filter as flt, location, postings
    assert flt.evaluate("Data Engineer", "python sql airflow", "v1").decision == "KEPT"
    assert location.classify("New York, NY", "")[0] == location.US
    assert postings.RAW_NAME.match(SOURCE["body_file"])
