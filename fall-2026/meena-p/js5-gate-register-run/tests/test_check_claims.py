"""Offline tests for scripts/check_claims.py (prompts/05_docs.md). Each test builds a tmp folder with
CONSTRUCTED evidence files and a CONSTRUCTED claims/claims.json; the set of git-tracked files is
passed in, so no git repository is needed."""

import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("check_claims", ROOT / "scripts" / "check_claims.py")
cc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cc)

EVIDENCE = "runs/CONSTRUCTED_evidence.txt"


@pytest.fixture
def root(tmp_path):
    (tmp_path / "runs").mkdir()
    (tmp_path / EVIDENCE).write_text("CONSTRUCTED\nverdict: REFUSED EMPTY_PROPOSAL\n")
    return tmp_path


def claims(root, evidence, expected="SUPPORTED", removed=()):
    (root / "claims").mkdir(exist_ok=True)
    data = {"claims": [{"id": "C1", "claim": "CONSTRUCTED claim", "evidence": evidence,
                        "status_expected": expected}], "removed": list(removed)}
    (root / "claims" / "claims.json").write_text(json.dumps(data))


def run(root, tracked, *args):
    lines = []
    code = cc.main(list(args), root=root, tracked=set(tracked), out=lines.append)
    return code, "\n".join(lines)


def test_supported_claim(root):
    claims(root, [{"file": EVIDENCE, "must_contain": "verdict: REFUSED EMPTY_PROPOSAL"}])
    code, text = run(root, {EVIDENCE})
    assert code == 0 and "C1 SUPPORTED (expected SUPPORTED)" in text
    assert "summary: 1 SUPPORTED, 0 UNSUPPORTED" in text


def test_missing_file_is_unsupported_and_fails(root):
    claims(root, [{"file": "runs/CONSTRUCTED_missing.txt", "must_contain": "x"}])
    code, text = run(root, {EVIDENCE})
    assert code == 1 and "C1 UNSUPPORTED (expected SUPPORTED, MISMATCH)" in text
    assert "runs/CONSTRUCTED_missing.txt: missing" in text


def test_wrong_string_is_unsupported(root):
    claims(root, [{"file": EVIDENCE, "must_contain": "verdict: APPROVED"}])
    code, text = run(root, {EVIDENCE})
    assert code == 1 and "does not contain 'verdict: APPROVED'" in text


def test_untracked_file_is_unsupported(root):
    claims(root, [{"file": EVIDENCE, "must_contain": "verdict: REFUSED EMPTY_PROPOSAL"}])
    code, text = run(root, set())
    assert code == 1 and f"{EVIDENCE}: not tracked by git" in text


def test_empty_file_and_no_evidence(root):
    (root / "runs" / "CONSTRUCTED_empty.txt").write_text("  \n")
    claims(root, [{"file": "runs/CONSTRUCTED_empty.txt", "must_contain": ""}])
    assert "runs/CONSTRUCTED_empty.txt: empty" in run(root, {"runs/CONSTRUCTED_empty.txt"})[1]
    claims(root, [], expected="UNSUPPORTED")
    code, text = run(root, set())
    assert code == 0 and "C1 UNSUPPORTED (expected UNSUPPORTED)" in text and "no evidence record" in text


def test_removed_claims_listed_and_outputs_never_overwritten(root):
    removed = [{"id": "O1", "claim": "CONSTRUCTED orphan", "origin": "a probe", "reason": "no record",
                "superseded_by": EVIDENCE}]
    claims(root, [{"file": EVIDENCE, "must_contain": "CONSTRUCTED"}], removed=removed)
    code, text = run(root, {EVIDENCE}, "--write", "--claims-md")
    assert code == 0 and "O1 REMOVED: CONSTRUCTED orphan" in text
    md = (root / "CLAIMS.md").read_text()
    assert "| C1 | CONSTRUCTED claim |" in md and "| SUPPORTED |" in md and "## Orphan claim removed" in md
    before = (root / cc.OUT).read_bytes()
    with pytest.raises(FileExistsError):
        run(root, {EVIDENCE}, "--write")
    assert (root / cc.OUT).read_bytes() == before
