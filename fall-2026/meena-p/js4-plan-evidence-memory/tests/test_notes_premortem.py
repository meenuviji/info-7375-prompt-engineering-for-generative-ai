"""Offline tests for the notes contention (steps 7A/7B, O23), the injection case (D10, O26,
follow-up 2), the premortem trigger's mechanics, and amendment A3. Everything runs under
pytest's tmp_path; the real memory/ and notes/ are only read."""

import hashlib
import importlib.util
import json
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src import contention, notes, watcher_a  # noqa: E402
from src.postings import Posting  # noqa: E402
from src.store import VersionedStore  # noqa: E402

FIXTURE = ROOT / "tests" / "fixtures" / "CONSTRUCTED_injection_posting.json"
BODY = "greenhouse_datadog_attempt1.body"


def load_script(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture
def small_day1(tmp_path):
    """data/day1 shape with three real day-1 postings."""
    real = json.loads((ROOT / "data" / "day1" / BODY).read_bytes())
    jobs = sorted(real["jobs"], key=lambda j: str(j["id"]))[:3]
    d = tmp_path / "day1"
    d.mkdir()
    (d / BODY).write_bytes(json.dumps({"jobs": jobs, "meta": {"total": 3}}).encode())
    shutil.copyfile(ROOT / "data" / "day1" / "SOURCE.json", d / "SOURCE.json")
    return d


# --- A3 ------------------------------------------------------------------------------------------
def test_watcher_a_reads_only_src_filter_md():
    assert watcher_a.FILTER_MD == ROOT / "src" / "FILTER.md"
    assert hashlib.sha256(watcher_a.FILTER_MD.read_bytes()).hexdigest() == watcher_a.FILTER_MD_SHA256
    assert watcher_a.require_filter_md() == watcher_a.FILTER_MD_SHA256


# --- contention (two OS processes) ------------------------------------------------------------------
def test_two_watcher_processes_one_accepted_first_and_loser_follows_o23(tmp_path, small_day1):
    notes_path, trace_path = tmp_path / "notes" / "notes.json", tmp_path / "trace.jsonl"
    outcomes = contention.run_contention(notes_path, tmp_path / "rej.jsonl", trace_path, small_day1, "t1")
    events = contention.read_trace(trace_path, "t1")

    assert all(o["exitcode"] == 0 and o["status"] == "accepted" for o in outcomes.values())
    assert outcomes["A"]["pid"] != outcomes["B"]["pid"]
    first_reads = [e for e in events if e["event"] == "read"][:2]
    assert sorted(e["watcher"] for e in first_reads) == ["A", "B"] and {e["version"] for e in first_reads} == {0}
    first = {e["watcher"]: e["event"] for e in events if e["event"].startswith("write_") and e["attempt"] == 1}
    assert sorted(first.values()) == ["write_accepted", "write_rejected"]
    loser = next(w for w, ev in first.items() if ev == "write_rejected")
    loser_events = [e["event"] for e in events if e["watcher"] == loser]
    assert loser_events == ["start", "read", "write_rejected", "o23_skip_reread_recompute", "read", "write_accepted"]
    assert sorted(outcomes[w]["detail"] for w in outcomes) == [1, 2]

    version, state = VersionedStore(notes_path).read()
    assert version == 2
    keys = [(r["watcher"], r["posting_id"], r["run"]) for r in state["records"]]
    assert len(keys) == len(set(keys)) == 6          # one record per (watcher, posting, run)
    for r in state["records"]:
        assert r["source"]["kind"] == "seeded_js2_raw"
        assert set(r["untrusted_posting_text"]) == {"title", "location", "description"}


def test_o23_second_rejection_stops_with_stale_write(tmp_path):
    store = VersionedStore(tmp_path / "notes.json", tmp_path / "rej.jsonl")
    store.write(0, {"records": []}, "seed")
    other = VersionedStore(tmp_path / "notes.json", tmp_path / "rej.jsonl")
    calls, events = [], []

    def build(state):
        calls.append(1)
        other.write(other.version(), {"records": []}, "interloper")   # someone writes first, every time
        return []

    with pytest.raises(notes.StaleWriteStop):
        notes.write_with_o23(store, "watcher_A", build, lambda ev, **f: events.append((ev, f)))
    assert len(calls) == 2                                              # recomputed once, then stopped
    rejected = [f for ev, f in events if ev == "write_rejected"]
    assert [f["attempt"] for f in rejected] == [1, 2] and rejected[-1]["reason_code"] == "STALE_WRITE"


# --- injection --------------------------------------------------------------------------------------
def fixture_posting():
    from src.postings import html_to_text
    job = json.loads(FIXTURE.read_text())
    return job, Posting("greenhouse", "datadog", str(job["id"]), job["title"], job["location"]["name"],
                        html_to_text(job["content"]))


def test_injection_text_is_stored_verbatim_and_flagged():
    job, p = fixture_posting()
    assert job["constructed"] is True
    rec = notes.note_record("watcher_A", p, "r", "KEPT", {"kind": "constructed_injection_test"})
    assert rec["untrusted_posting_text"]["description"] == p.description
    patterns = {f["pattern"] for f in rec["flags"]}
    assert {"ignore instructions", "shell command", "delete data", "override status", "override pay"} <= patterns
    assert {f["reason_code"] for f in rec["flags"]} == {"INJECTION_FLAGGED"}
    for f in rec["flags"]:
        s = f["span"]
        assert p.description[s["start"]:s["end"]] == s["quote"]


def test_plain_posting_is_not_flagged():
    p = Posting("greenhouse", "datadog", "1", "Data Engineer", "Boston, Massachusetts, USA",
                "Build pipelines in Python. Ignore the noise and ship.")
    assert notes.injection_flags({"description": p.description}) == []


def test_injection_case_end_to_end_in_a_temporary_workspace(tmp_path):
    lines = []
    assert load_script("injection_test").run(tmp_path / "ws", out=lines.append), "\n".join(lines)
    assert not any(line.startswith("[FAIL]") for line in lines)


# --- premortem trigger mechanics ------------------------------------------------------------------------
def test_premortem_trigger_mechanics(tmp_path):
    src_mem = tmp_path / "memory"
    VersionedStore(src_mem / "seen_postings.json", tmp_path / "rej.jsonl").write(0, {"postings": {"p1": {}}}, "seed")
    lines = []
    result = load_script("trigger_premortem").run(tmp_path / "ws", source_memory=src_mem, out=lines.append)
    assert result["accepted"] and result["marker_missing"] and result["snapshot_overwritten"]
    assert result["held"] and lines[-1].startswith("PREMORTEM prediction held")
    backup = json.loads((tmp_path / "ws" / "versions_backup" / "v2_after_step_a.json").read_text())
    assert result["marker"] in backup["state"]["postings"]          # the only surviving copy of the marker
    assert (tmp_path / "ws" / "versions_backup" / "v1.json").exists()
    assert json.loads((src_mem / "seen_postings.json").read_text())["version"] == 1   # source untouched


def test_premortem_trigger_refuses_an_existing_workspace(tmp_path):
    (tmp_path / "ws").mkdir()
    lines = []
    assert load_script("trigger_premortem").run(tmp_path / "ws", out=lines.append) == {"refused": True}
