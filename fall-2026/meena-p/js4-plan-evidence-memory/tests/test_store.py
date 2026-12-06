"""Tests for src/store.py (the versioned compare-and-swap store). Offline; every test
works under pytest's tmp_path, never in memory/ or notes/."""

import json
import multiprocessing as mp
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.store import StaleWriteError, VersionedStore, memory_store, notes_store  # noqa: E402


def make_store(tmp_path, name="seen_postings.json"):
    return VersionedStore(tmp_path / "memory" / name, tmp_path / "runs" / "stale_write_rejections.jsonl")


def rejections(tmp_path):
    log = tmp_path / "runs" / "stale_write_rejections.jsonl"
    return [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []


def test_missing_file_is_version_0_and_first_write_makes_version_1(tmp_path):
    store = make_store(tmp_path)
    assert store.read() == (0, None)
    assert store.write(0, {"a": 1}, "w") == 1
    assert store.read() == (1, {"a": 1})


def test_versions_go_up_by_exactly_one(tmp_path):
    store = make_store(tmp_path)
    seen = []
    for i in range(5):
        expected = store.version()
        seen.append(store.write(expected, {"i": i}, "w"))
        assert store.version() == expected + 1
    assert seen == [1, 2, 3, 4, 5]


def test_stale_write_is_rejected_logged_and_leaves_file_byte_identical(tmp_path):
    store = make_store(tmp_path)
    store.write(0, {"a": 1}, "first")
    store.write(1, {"a": 2}, "second")
    before = store.path.read_bytes()
    snapshots_before = sorted(p.name for p in store.versions_dir.iterdir())

    with pytest.raises(StaleWriteError) as exc:
        store.write(1, {"a": "stale"}, "late-writer")

    assert (exc.value.expected, exc.value.found) == (1, 2)
    assert store.path.read_bytes() == before
    assert sorted(p.name for p in store.versions_dir.iterdir()) == snapshots_before
    [entry] = rejections(tmp_path)
    assert set(entry) == {"time", "file", "writer", "expected", "found"}
    assert (entry["writer"], entry["expected"], entry["found"]) == ("late-writer", 1, 2)
    assert entry["file"].endswith("seen_postings.json")


def test_expected_version_ahead_of_disk_is_also_stale(tmp_path):
    store = make_store(tmp_path)
    with pytest.raises(StaleWriteError):
        store.write(1, {"a": 1}, "w")       # nothing on disk yet: found 0
    assert not store.path.exists()
    assert [(r["expected"], r["found"]) for r in rejections(tmp_path)] == [(1, 0)]


def test_snapshots_equal_the_accepted_states(tmp_path):
    store = make_store(tmp_path)
    accepted = {}
    for i in range(3):
        v = store.write(store.version(), {"i": i}, f"w{i}")
        accepted[v] = store.path.read_bytes()
    with pytest.raises(StaleWriteError):
        store.write(1, {"i": "stale"}, "late")
    assert sorted(p.name for p in store.versions_dir.iterdir()) == ["v1.json", "v2.json", "v3.json"]
    for v, data in accepted.items():
        assert store.snapshot_path(v).read_bytes() == data
        assert json.loads(data)["state"] == {"i": v - 1}


def _race_worker(path, log, barrier, name, results):
    store = VersionedStore(path, log)
    expected = store.version()            # both processes read the same version ...
    barrier.wait()                        # ... before either writes
    try:
        results.put((name, "accepted", store.write(expected, {"writer": name}, name)))
    except StaleWriteError as e:
        results.put((name, "stale", e.found))


def test_two_processes_racing_give_one_accepted_write_and_one_stale_error(tmp_path):
    store = make_store(tmp_path, "notes.json")
    store.write(0, {"writer": "seed"}, "seed")
    ctx = mp.get_context("spawn")
    barrier, results = ctx.Barrier(2), ctx.Queue()
    procs = [ctx.Process(target=_race_worker,
                         args=(store.path, store.rejections_log, barrier, name, results))
             for name in ("7A", "7B")]
    for p in procs:
        p.start()
    for p in procs:
        p.join(timeout=60)
        assert p.exitcode == 0
    outcomes = sorted(results.get(timeout=5) for _ in procs)

    kinds = sorted(o[1] for o in outcomes)
    assert kinds == ["accepted", "stale"]
    winner = next(o[0] for o in outcomes if o[1] == "accepted")
    assert store.read() == (2, {"writer": winner})
    [entry] = rejections(tmp_path)
    assert (entry["expected"], entry["found"]) == (1, 2)


def test_memory_and_notes_use_the_same_store_class(tmp_path):
    m, n = memory_store(tmp_path), notes_store(tmp_path)
    assert type(m) is type(n) is VersionedStore
    assert m.path == tmp_path / "memory" / "seen_postings.json"
    assert n.path == tmp_path / "notes" / "notes.json"
    assert m.rejections_log == n.rejections_log == tmp_path / "runs" / "stale_write_rejections.jsonl"
